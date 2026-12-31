"""Killable, side-effect-free evaluation of native refinement proposals.

Only the parent may publish an accepted result. The worker owns containment,
geometry checks, rendering and image metrics; abandoning it cannot write a
preview or replace the retained SVG.
"""
import base64
import contextlib
import ctypes
import json
import os
from pathlib import Path
import queue
import signal
import subprocess
import sys
import threading
import time


def _windows_job(process):
    """Kill the whole evaluation tree when the parent closes this job handle."""
    from ctypes import wintypes
    size = ctypes.c_size_t
    class Limits(ctypes.Structure):
        _fields_ = [('process_time',ctypes.c_longlong),('job_time',ctypes.c_longlong),
                    ('flags',wintypes.DWORD),('minimum',size),('maximum',size),
                    ('active',wintypes.DWORD),('affinity',size),
                    ('priority',wintypes.DWORD),('scheduling',wintypes.DWORD)]
    class IO(ctypes.Structure):
        _fields_ = [(name,ctypes.c_ulonglong) for name in ('read','write','other','read_bytes','write_bytes','other_bytes')]
    class Extended(ctypes.Structure):
        _fields_ = [('basic',Limits),('io',IO),('process_memory',size),('job_memory',size),
                    ('peak_process',size),('peak_job',size)]
    kernel = ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p,wintypes.LPCWSTR]
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD]
    kernel.SetInformationJobObject.restype = wintypes.BOOL
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE,wintypes.HANDLE]
    kernel.AssignProcessToJobObject.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    handle = kernel.CreateJobObjectW(None,None)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    limits = Extended()
    limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if (not kernel.SetInformationJobObject(handle,9,ctypes.byref(limits),ctypes.sizeof(limits))
            or not kernel.AssignProcessToJobObject(handle,wintypes.HANDLE(int(process._handle)))):
        error = ctypes.get_last_error()
        kernel.CloseHandle(handle)
        raise ctypes.WinError(error)
    return lambda:kernel.CloseHandle(handle)


def _reap(process):
    """Reap already killed processes without spending another region's budget."""
    try:
        process.wait()
    finally:
        for stream in (process.stdin,process.stdout):
            if stream is not None:
                with contextlib.suppress(OSError,ValueError):
                    stream.close()


def _exchange(process,request,responses):
    try:
        process.stdin.write(json.dumps(request,ensure_ascii=False)+'\n')
        process.stdin.flush()
        response = json.loads(process.stdout.readline())
        responses.put(response)
    except (OSError,ValueError,TypeError):
        responses.put(dict(status='error'))


class EvaluationWorker:
    def __init__(self,context):
        self.context = context
        self.process = None
        self.close_job = None
        self.sequence = 0
        self.ready = False

    def close(self):
        process,self.process = self.process,None
        job,self.close_job = self.close_job,None
        self.ready = False
        if job is not None:
            job()
        elif process is not None:
            with contextlib.suppress(OSError):
                if os.name == 'nt':
                    process.kill()
                else:
                    os.killpg(process.pid,signal.SIGKILL)
        if process is not None:
            threading.Thread(target=_reap,args=(process,),daemon=True).start()

    def _start(self):
        environment = os.environ.copy()
        environment['PYTHONPATH'] = os.pathsep.join(dict.fromkeys(
            [p or os.getcwd() for p in sys.path]+environment.get('PYTHONPATH','').split(os.pathsep)))
        options = ({'creationflags':subprocess.CREATE_NO_WINDOW} if os.name=='nt'
                   else {'start_new_session':True})
        self.process = subprocess.Popen([sys.executable,'-m','src.imageConverterNativeEvaluation'],
            cwd=str(Path(__file__).resolve().parents[1]),env=environment,
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
            text=True,encoding='utf-8',**options)
        if os.name == 'nt':
            try:
                # No request is sent until assignment succeeds. Thus the child
                # cannot launch an unsupervised containment/renderer process.
                self.close_job = _windows_job(self.process)
            except OSError:
                self.close()
                raise

    def _request(self,request,*,deadline):
        if time.monotonic()>=deadline:
            return dict(status='deadline')
        request = dict(request)
        self.sequence += 1
        request['id'] = self.sequence
        try:
            if self.process is None:
                self._start()
                request['context'] = self.context
            remaining = deadline-time.monotonic()
            if remaining<=0:
                self.close()
                return dict(status='deadline')
            responses = queue.Queue(maxsize=1)
            threading.Thread(target=_exchange,args=(self.process,request,responses),daemon=True).start()
            remaining = deadline-time.monotonic()
            if remaining<=0:
                self.close()
                return dict(status='deadline')
            response = responses.get(timeout=remaining)
            # A completed but late response is not a publication permission.
            if time.monotonic()>=deadline:
                self.close()
                return dict(status='deadline')
            if not isinstance(response,dict) or response.get('id')!=request['id']:
                self.close()
                return dict(status='error')
            if not response.get('context_ready',True):
                self.close()
            return response
        except queue.Empty:
            self.close()
            return dict(status='deadline')
        except (OSError,ValueError,TypeError):
            self.close()
            return dict(status='error')

    def prepare(self,*,deadline):
        if self.ready and self.process is not None and self.process.poll() is None:
            return dict(status='ready',started=False)
        if self.ready:
            self.close()
        starting = self.process is None
        response = self._request(dict(op='prepare'),deadline=deadline)
        self.ready = response.get('status')=='ready' and response.get('context_ready',False)
        if response.get('status')=='ready' and not self.ready:
            self.close()
            return dict(status='error',started=starting)
        return dict(response,started=starting)

    def evaluate(self,svg,*,deadline):
        return self._request(dict(svg=svg),deadline=deadline)


class EvaluationContext:
    def __init__(self,context):
        import numpy as np
        from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
        from src.imageConverterTemplateTopology import TemplateTopology
        from src.iCCModules.imageCompositeConverterLineEvidence import UnresolvedTemplateLines,line_evidence
        self.width,self.height = context['width'],context['height']
        raw = base64.b64decode(context['target'],validate=True)
        self.target = np.frombuffer(raw,dtype=np.uint8).reshape(self.height,self.width,3).copy()
        self.assertions = description_assertions(context['description'])
        self.topology = TemplateTopology(context['baseline'],self.width,self.height)
        self.unresolved = UnresolvedTemplateLines(self.target,context['baseline'])
        self.lines = line_evidence(self.target)

    def prepare(self):
        # Load the same stack as evaluate(), without rendering a proposal or
        # publishing anything. In particular load Windows' gradient DLLs now.
        import cv2
        import fitz
        from src.iCCModules.imageCompositeConverterRendering import render_svg_to_numpy_inprocess
        from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality
        if os.name=='nt':
            from src.iCCModules.imageCompositeConverterSystemFonts import _libraries
            _libraries()

    def evaluate(self,svg):
        import cv2
        import fitz
        import numpy as np
        from src.iCCModules.imageCompositeConverterCanvas import contain_svg
        from src.iCCModules.imageCompositeConverterDescriptionLanguage import validate_supported_svg_assertions
        from src.iCCModules.imageCompositeConverterDescriptionScene import validate_known_geometry
        from src.iCCModules.imageCompositeConverterRendering import render_svg_to_numpy_inprocess
        from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality
        gaps = validate_supported_svg_assertions(svg,self.assertions)
        if self.topology.error(svg) or self.unresolved.error(svg):
            return dict(status='invalid')
        contained = contain_svg(svg,self.width,self.height)
        gaps = list(dict.fromkeys(gaps+validate_supported_svg_assertions(contained,self.assertions)))
        validate_known_geometry(contained,self.assertions)
        if self.topology.error(contained) or self.unresolved.error(contained):
            return dict(status='invalid')
        bgr = render_svg_to_numpy_inprocess(contained,self.width,self.height,
            fitz_module=fitz,np_module=np,cv2_module=cv2,constrain_canvas=False,prefer_standards=True)
        if bgr is None or bgr.shape!=(self.height,self.width,3):
            return dict(status='error')
        pixels = cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)
        quality = vector_candidate_quality(self.target,pixels,contained)
        error = float(np.square(self.target.astype(float)-pixels.astype(float)).mean()/255**2)
        loss = error+.1*self.lines.measure(pixels)['violation']
        return dict(status='ok',svg=contained,quality=quality,loss=float(loss),description_gaps=gaps,
                    pixels=base64.b64encode(pixels.tobytes()).decode('ascii'))


def _serve():
    context = None
    for line in sys.stdin:
        request = {}
        try:
            request = json.loads(line)
            with contextlib.redirect_stdout(sys.stderr):
                if 'context' in request:
                    context = EvaluationContext(request['context'])
                if context is None:
                    response = dict(status='error')
                elif request.get('op')=='prepare':
                    context.prepare()
                    response = dict(status='ready')
                else:
                    response = context.evaluate(request['svg'])
        except ValueError:
            response = dict(status='invalid')
        except Exception:
            response = dict(status='error')
        response['id'] = request.get('id')
        response['context_ready'] = context is not None
        print(json.dumps(response,ensure_ascii=False,default=lambda value:value.tolist()),flush=True)


if __name__=='__main__':
    _serve()
