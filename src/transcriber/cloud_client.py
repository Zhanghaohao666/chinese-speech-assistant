"""Streaming HTTPS client; tokens never enter job config, stdout or result JSON."""
import base64
import ctypes
import http.client
import json
import os
from pathlib import Path
import ssl
import time
from urllib.parse import urlsplit

class CloudTransientError(RuntimeError):
    """Gateway can briefly disappear while the SSH tunnel reconnects."""

def _protect(data, decrypt=False):
    if os.name != 'nt':
        raise RuntimeError('客户端访问密钥使用 Windows 用户加密，请在 Windows 客户端配置')
    from ctypes import wintypes
    class Blob(ctypes.Structure):
        _fields_=[('size',wintypes.DWORD),('data',ctypes.POINTER(ctypes.c_ubyte))]
    buf=ctypes.create_string_buffer(data)
    source=Blob(len(data),ctypes.cast(buf,ctypes.POINTER(ctypes.c_ubyte)))
    dest=Blob()
    crypt=ctypes.WinDLL('crypt32',use_last_error=True)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.LocalFree.argtypes=[ctypes.c_void_p]
    kernel.LocalFree.restype=ctypes.c_void_p
    func=crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    if not func(ctypes.byref(source),None,None,None,None,1,ctypes.byref(dest)):
        raise ctypes.WinError(ctypes.get_last_error())
    try: return ctypes.string_at(dest.data,dest.size)
    finally: kernel.LocalFree(dest.data)

def save_credentials(path,url,token):
    validate_url(url)
    if len(token.strip())<32: raise ValueError('访问密钥不完整')
    data={'url':url.rstrip('/'),'token_dpapi':base64.b64encode(_protect(token.strip().encode())).decode()}
    from .engine import save_json
    save_json(path,data)

def load_credentials(path):
    data=json.loads(Path(path).read_text(encoding='utf-8'))
    validate_url(data['url'])
    return data['url'],_protect(base64.b64decode(data['token_dpapi']),True).decode()

def validate_url(url):
    parsed=urlsplit(url)
    if parsed.scheme!='https' or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError('请填写 HTTPS 服务地址，例如 https://服务器:8443/speech/v1')
    return parsed

class CloudAPI:
    def __init__(self,url,token,timeout=30):
        self.url=validate_url(url)
        self.token=token
        self.timeout=timeout

    def request(self,method,path,audio=None,hotwords='',progress=None,cancel=None,download_progress=None,engine='qwen'):
        conn=http.client.HTTPSConnection(self.url.hostname,self.url.port or 443,
                                        timeout=self.timeout,context=ssl.create_default_context())
        try:
            target=self.url.path.rstrip('/')+path
            headers={'Authorization':'Bearer '+self.token,'Accept':'application/json'}
            if audio:
                total=Path(audio).stat().st_size
                if not 0<total<=1024**3: raise ValueError('云端录音大小须大于 0 且不超过 1 GB')
                headers.update({'Content-Length':str(total),'Content-Type':'application/octet-stream',
                    'X-ASR-Options':base64.b64encode(json.dumps({'hotwords':hotwords,'engine':engine}).encode()).decode()})
                conn.putrequest(method,target)
                for k,v in headers.items(): conn.putheader(k,v)
                conn.endheaders()
                sent=0
                with Path(audio).open('rb') as f:
                    while block:=f.read(256*1024):
                        if cancel and cancel(): raise InterruptedError('上传已取消')
                        conn.send(block)
                        sent+=len(block)
                        if progress: progress(sent,total)
            else:
                conn.request(method,target,headers=headers)
            response=conn.getresponse()
            if download_progress and 200 <= response.status < 300:
                total=int(response.getheader('Content-Length') or 0)
                raw=bytearray()
                download_progress(0,total)
                while True:
                    if cancel and cancel(): raise InterruptedError('回传已取消')
                    block=response.read(64*1024)
                    if not block: break
                    raw.extend(block)
                    if len(raw)>32*1024*1024: raise RuntimeError('服务器结果超出允许大小')
                    download_progress(len(raw),total)
                if total and len(raw)!=total: raise http.client.IncompleteRead(bytes(raw),total-len(raw))
            else:
                raw=response.read(32*1024*1024+1)
            if len(raw)>32*1024*1024: raise RuntimeError('服务器结果超出允许大小')
            if response.status in (502,503,504):
                raise CloudTransientError(f'云端连接暂时不可用（HTTP {response.status}）')
            try: data=json.loads(raw)
            except ValueError: raise RuntimeError(f'服务器 HTTP {response.status}，请检查服务和网络') from None
            if response.status>=400: raise RuntimeError(data.get('error',f'服务器 HTTP {response.status}'))
            return data
        finally: conn.close()

def run_cloud_job(config,emit):
    from .engine import save_json
    from .reading import prepare_project
    started=time.monotonic()
    job=Path(config['job_dir'])
    cancel=lambda:(job/'cancel.request').exists()
    url,token=load_credentials(config['cloud_credentials'])
    api=CloudAPI(url,token)
    from .asr_backends import ENGINES
    engine=config.get('engine','qwen')
    if engine not in ('qwen','firered'): raise ValueError('云端支持 Qwen / FireRed 两种高质量模型')
    jid=None
    complete=False
    def read_with_retry(path,download_progress=None):
        for attempt in range(10):
            if cancel(): raise InterruptedError('云端任务已取消')
            try: return api.request('GET',path,download_progress=download_progress,cancel=cancel)
            except InterruptedError: raise
            except (OSError,http.client.HTTPException,CloudTransientError):
                if attempt==9: raise
                emit('network','云端连接暂时中断，正在重连…',None)
                time.sleep(2)
    try:
        health=read_with_retry('/health')
        supported=health.get('engines',{'qwen':health.get('model','Qwen3-ASR-1.7B')})
        if engine not in supported: raise RuntimeError('服务器尚未部署所选模型：'+ENGINES[engine]['name'])
        emit('device',f"云端 {supported[engine]} · {health.get('gpu','GPU')} · {health.get('precision','float16')}",0)
        emit('upload','上传录音 0%',0)
        last=[-1]
        def upload(sent,total):
            pct=int(sent*100/total)
            if pct!=last[0]:
                last[0]=pct
                emit('upload',f'上传录音 {pct}%（{sent/1024**2:.1f} / {total/1024**2:.1f} MB）',pct)
        info=api.request('POST','/jobs',audio=config['audio'],hotwords=config.get('hotwords','') if engine=='qwen' else '',progress=upload,cancel=cancel,engine=engine)
        emit('upload','上传录音 100% · 服务器已接收',100)
        jid=info['id']
        save_json(job/'cloud_job.json',{'id':jid,'url':url})
        last_status=None
        failures=0
        while time.monotonic()-started<10800:
            if cancel(): raise InterruptedError('云端任务已取消')
            try:
                state=api.request('GET','/jobs/'+jid)
                failures=0
            except (OSError,http.client.HTTPException,CloudTransientError):
                failures+=1
                if failures>10: raise
                emit('network','网络暂时断开，正在重连原任务（不会重复提交）',None)
                time.sleep(2)
                continue
            pct=max(0,min(100,int(state.get('progress') or 0)))
            message=('服务器排队 · 0%' if state['status']=='queued' else f'服务器处理 {pct}%')+' · '+state.get('message','等待服务器')
            if message!=last_status:
                emit('cloud',message,pct)
                last_status=message
            if state['status']=='done': break
            if state['status'] in ('failed','cancelled'): raise RuntimeError(message)
            time.sleep(1)
        else: raise TimeoutError('等待云端结果超时')
        emit('download','回传结果 0%',0)
        last_download=[-1]
        def download(received,total):
            pct=min(100,int(received*100/total)) if total else None
            if pct!=last_download[0] or pct is None:
                last_download[0]=pct
                message=f'回传结果 {pct}%（{received/1024:.0f} / {total/1024:.0f} KB）' if total else f'回传结果 · 已接收 {received/1024:.0f} KB'
                emit('download',message,pct)
        result=read_with_retry('/jobs/'+jid+'/result',download)
        if result.get('engine') != engine:
            raise RuntimeError('服务器返回的模型与所选模型不一致，请联系管理员')
        result['audio']=str(Path(config['audio']).resolve())
        result['title']=Path(config['audio']).stem
        result['cloud_job_id']=jid
        result['server_elapsed_seconds']=result.get('elapsed_seconds')
        result['elapsed_seconds']=round(time.monotonic()-started,2)
        result['model_name']='云端 · '+result.get('model_name',ENGINES[engine]['name'])
        result=prepare_project(result)
        save_json(job/'result.json',result)
        complete=True
        emit('download','回传结果 100% · 已保存到本机',100)
        emit('done',str(job/'result.json'),100)
        return result
    finally:
        if jid and not complete:
            try: api.request('DELETE','/jobs/'+jid)
            except Exception: pass
