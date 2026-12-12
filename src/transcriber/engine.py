from __future__ import annotations

import gc
import json
import os
from pathlib import Path
import subprocess
import time
import wave

from .timeline import restore_punctuation, sentences, validate_segments, reconcile_model_boundaries
from .reading import prepare_project

ASR_REPO = 'Qwen/Qwen3-ASR-1.7B-hf'
ALIGN_REPO = 'Qwen/Qwen3-ForcedAligner-0.6B-hf'
REVISIONS = {ASR_REPO: 'bcd2b5b7f32b480ab5790554cfa8347f246a14f3',
             ALIGN_REPO: 'c07281df297b9905d24a508279258cccf987a064'}


def save_json(path, data):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(path)


def model_path(repo, root, emit):
    folder = Path(root) / repo.split('/')[-1]
    needed = ['config.json', 'model.safetensors', 'processor_config.json', 'tokenizer.json', 'tokenizer_config.json', 'chat_template.jinja']
    if not all((folder / f).is_file() for f in needed):
        from huggingface_hub import snapshot_download
        emit('download', f'首次下载 {repo}（下载进度见日志；缓存后可离线使用）', None)
        snapshot_download(repo, revision=REVISIONS[repo], local_dir=str(folder),
                          allow_patterns=['*.json', '*.safetensors', '*.jinja', 'README.md'], max_workers=2)
    return str(folder)


def prepare_audio(source, output, ffmpeg):
    flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    subprocess.run([str(ffmpeg), '-nostdin', '-hide_banner', '-loglevel', 'error', '-y',
                    '-i', str(source), '-vn', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', str(output)],
                   check=True, capture_output=True, creationflags=flags)


def split_audio(path, directory, max_seconds=45, overlap=.8):
    """Disk-backed bounded chunks, preferring a quiet cut; overlap avoids cutting a phoneme."""
    import numpy as np
    import soundfile as sf
    chunks = []
    with wave.open(str(path), 'rb') as f:
        sr, total = f.getframerate(), f.getnframes()
        duration = total / sr
        start = 0
        while start < total:
            end = min(total, start + round(max_seconds * sr))
            if end < total:
                search_start = max(start + int(20 * sr), end - 10 * sr)
                f.setpos(search_start)
                audio = np.frombuffer(f.readframes(end - search_start), dtype=np.int16).astype(np.float32) / 32768
                width = int(.1 * sr)
                rms = np.array([np.sqrt(np.mean(audio[i:i+width]**2)) for i in range(0, len(audio)-width, width)])
                if len(rms) and rms.min() < .015:
                    end = search_start + int(rms.argmin()) * width + width // 2
            a, b = max(0, start - round(overlap*sr)), min(total, end + round(overlap*sr))
            f.setpos(a)
            samples = np.frombuffer(f.readframes(b-a), dtype=np.int16).astype(np.float32)/32768
            name = Path(directory) / f'chunk_{len(chunks):05d}.wav'
            sf.write(str(name), samples, sr, subtype='PCM_16')
            chunks.append({'path': str(name), 'offset': a/sr, 'core_start': start/sr, 'core_end': end/sr})
            start = end
    return duration, chunks


def recognition_inputs(processor, samples, language='Chinese', hotwords=''):
    # The pinned Transformers helper silently ignores prompt=. Use the official
    # chat template directly, with vocabulary in system and forced-language prefill.
    messages = [
        {'role': 'system', 'content': [{'type': 'text', 'text': ('Vocabulary: ' + hotwords) if hotwords else ''}]},
        {'role': 'user', 'content': [{'type': 'audio', 'audio': samples}]},
        {'role': 'assistant', 'content': [{'type': 'text', 'text': f'language {language}<asr_text>'}]},
    ]
    return processor.apply_chat_template(messages, tokenize=True, return_dict=True,
                                         continue_final_message=True, add_generation_prompt=False)


def run_job(config, emit):
    started = time.perf_counter()
    emit('init', '初始化本地识别组件（首次启动较慢）', 0)
    import torch
    import soundfile as sf
    from transformers import AutoProcessor, AutoModelForMultimodalLM, AutoModelForTokenClassification

    job = Path(config['job_dir'])
    job.mkdir(parents=True, exist_ok=True)
    source = Path(config['audio']).resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    emit('decode', '正在解码音频', 2)
    audio_path = job / 'audio.wav'
    prepare_audio(source, audio_path, config['ffmpeg'])
    duration, chunks = split_audio(audio_path, job)
    if not chunks:
        raise ValueError('音频为空')
    asr_dir = model_path(ASR_REPO, config['models_dir'], emit)
    align_dir = model_path(ALIGN_REPO, config['models_dir'], emit)
    device = config.get('device', 'auto')
    use_gpu = device != 'cpu' and torch.cuda.is_available()
    if device == 'cuda' and not use_gpu:
        raise RuntimeError('没有可用的 CUDA。请改选自动或 CPU。')
    dtype = torch.bfloat16 if use_gpu else torch.float32
    kwargs = {'dtype': dtype, 'attn_implementation': 'sdpa', 'local_files_only': True}
    if use_gpu:
        # Reserve activations and desktop VRAM. Accelerate may offload weights to CPU.
        free, _ = torch.cuda.mem_get_info()
        budget = max(256 * 1024**2, free - 1200 * 1024**2)
        kwargs.update(device_map='auto', max_memory={0: budget, 'cpu': '22GiB'})
    else:
        kwargs['device_map'] = 'cpu'
        torch.set_num_threads(min(8, os.cpu_count() or 4))
    emit('load_asr', '加载 Qwen3-ASR-1.7B（GPU/CPU 自动分配）' if use_gpu else '加载 Qwen3-ASR-1.7B（CPU）', 8)
    processor = AutoProcessor.from_pretrained(asr_dir, local_files_only=True)
    model = AutoModelForMultimodalLM.from_pretrained(asr_dir, **kwargs).eval()
    placement = {k: str(v) for k, v in getattr(model, 'hf_device_map', {}).items()}
    execution = {'asr_first_parameter_device': str(model.device), 'cuda_available': torch.cuda.is_available(),
                 'torch': torch.__version__, 'asr_cuda_allocated_mb': round(torch.cuda.memory_allocated()/1024**2) if use_gpu else 0}
    emit('device', f"实际识别设备：{model.device}；CUDA 模型内存约 {execution['asr_cuda_allocated_mb']} MB", 9)
    transcript_chunks = []
    for i, chunk in enumerate(chunks):
        emit('asr', f'识别中文 {i+1}/{len(chunks)}', 10 + round(42*i/len(chunks)))
        samples, sr = sf.read(chunk['path'], dtype='float32')
        inputs = recognition_inputs(processor, samples, config.get('language', 'Chinese'), config.get('hotwords', ''))
        inputs = inputs.to(model.device, dtype)
        with torch.inference_mode():
            ids = model.generate(**inputs, max_new_tokens=2048, do_sample=False)
        generated = ids[:, inputs['input_ids'].shape[1]:]
        if generated.shape[1] >= 2048:
            raise RuntimeError('识别达到输出长度上限，请使用更短的音频分块。')
        parsed = processor.decode(generated, return_format='parsed')[0]
        transcript_chunks.append({**chunk, 'text': parsed['transcription'], 'language': parsed.get('language') or 'Chinese'})
        save_json(job / 'transcript_checkpoint.json', transcript_chunks)
        emit('text', parsed['transcription'], None)
        del inputs, ids, generated
    del model, processor
    gc.collect()
    if use_gpu:
        torch.cuda.empty_cache()
        free, _ = torch.cuda.mem_get_info()
        kwargs['max_memory'] = {0: max(256*1024**2, free-800*1024**2), 'cpu': '22GiB'}
    emit('load_align', '加载 Qwen3-ForcedAligner-0.6B，计算字词真实时间位置', 55)
    processor = AutoProcessor.from_pretrained(align_dir, local_files_only=True)
    model = AutoModelForTokenClassification.from_pretrained(align_dir, **kwargs).eval()
    execution['aligner_first_parameter_device'] = str(model.device)
    words = []
    for i, chunk in enumerate(transcript_chunks):
        emit('align', f'时间对齐 {i+1}/{len(chunks)}', 60 + round(22*i/len(chunks)))
        if not chunk['text'].strip():
            continue
        samples, sr = sf.read(chunk['path'], dtype='float32')
        inputs, word_lists = processor.prepare_forced_aligner_inputs(audio=samples, transcript=chunk['text'], language=chunk['language'])
        inputs = inputs.to(model.device, dtype)
        with torch.inference_mode():
            outputs = model(**inputs)
        stamps = processor.decode_forced_alignment(logits=outputs.logits, input_ids=inputs['input_ids'],
                                                  word_lists=word_lists, timestamp_token_id=model.config.timestamp_token_id)[0]
        aligned = restore_punctuation(chunk['text'], stamps, chunk['offset'])
        # Keep each boundary word once; overlap is context, not duplicate transcript.
        words.extend(w for w in aligned if chunk['core_start'] <= (w['start']+w['end'])/2 < chunk['core_end'])
        save_json(job / 'alignment_checkpoint.json', words)
        del inputs, outputs
    del model, processor
    gc.collect()
    if use_gpu:
        torch.cuda.empty_cache()
    emit('segment', '按句号、停顿与字幕时长整理，保留原始识别文字', 84)
    segments, boundary_adjustments = reconcile_model_boundaries(sentences(words))
    validate_segments(segments, duration)
    if boundary_adjustments:
        merged = sum(item.get('kind') == 'merge' for item in boundary_adjustments)
        emit('boundary', f'已自动处理 {len(boundary_adjustments)} 处模型时间重叠（其中合并 {merged} 处），全部文字及原始字词时间已保留。', 85)
    if not segments:
        raise ValueError('未识别到可对齐的讲话，原始识别结果已保留在任务目录。')
    result = {'schema': 1, 'audio': str(source), 'duration': duration, 'segments': segments,
              'words': words, 'raw_chunks': transcript_chunks, 'edited': False,
              'models': REVISIONS, 'device_map': placement, 'execution': execution,
              'boundary_adjustments': boundary_adjustments,
              'elapsed_seconds': round(time.perf_counter()-started, 2)}
    result = prepare_project(result)
    if config.get('diarization', True):
        def speaker_emit(stage, message, progress):
            emit(stage, message, None if progress is None else 85 + round(progress*.14))
        result = add_speakers_safely(result, audio_path, config, speaker_emit)
    result['elapsed_seconds'] = round(time.perf_counter()-started, 2)
    save_json(job / 'result.json', result)
    emit('done', str(job / 'result.json'), 100)
    return result


def add_speakers_safely(project, audio_path, config, emit):
    """A diarization failure must not discard a successful transcription."""
    from copy import deepcopy
    from .diarization import detect_speakers, apply_speakers
    try:
        turns, info = detect_speakers(audio_path, config['models_dir'], emit, config.get('num_speakers', 0))
        return apply_speakers(project, turns, info)
    except Exception as error:
        result = deepcopy(project)
        result['diarization'] = {'status': 'failed', 'error': str(error)}
        emit('warning', '说话人分离未完成，转写文字已保留，可重试：'+str(error), 99)
        return result


def run_speaker_job(config, emit):
    """Apply speakers to an existing project, preserving edited text and originals."""
    started = time.perf_counter()
    job = Path(config['job_dir'])
    job.mkdir(parents=True, exist_ok=True)
    result = prepare_project(json.loads(Path(config['source_project']).read_text(encoding='utf-8')))
    audio = job/'audio.wav'
    emit('decode', '解码录音，保留已有文字与修改，仅补做说话人分离', 0)
    prepare_audio(result['audio'], audio, config['ffmpeg'])
    result = add_speakers_safely(result, audio, config, emit)
    result['last_operation'] = 'diarization'
    result['last_operation_seconds'] = round(time.perf_counter()-started, 2)
    result['edited'] = False
    save_json(job/'result.json', result)
    emit('done', str(job/'result.json'), 100)
    return result
