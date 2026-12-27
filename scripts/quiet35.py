"""Optional, process-local quiet mode for a concurrent foreground task."""
import os,sys
def start():
 if os.getenv('R35_ECO')!='1':return
 for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
 os.environ['CUDA_VISIBLE_DEVICES']='-1'
 if sys.platform=='win32':
  import ctypes
  dll=ctypes.WinDLL('kernel32',use_last_error=True)
  dll.GetCurrentProcess.restype=ctypes.c_void_p
  dll.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_ulong]
  if not dll.SetPriorityClass(dll.GetCurrentProcess(),0x40):raise ctypes.WinError(ctypes.get_last_error())
def single():
 if os.getenv('R35_ECO')=='1':
  import torch
  torch.set_num_threads(1)
