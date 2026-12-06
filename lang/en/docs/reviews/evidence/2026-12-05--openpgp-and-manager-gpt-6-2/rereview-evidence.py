import sys,types,importlib.util,pathlib,hashlib,time,base64,io,zipfile,tempfile,subprocess
from cryptography.hazmat.primitives.asymmetric import rsa,dsa,padding,utils
from cryptography.hazmat.primitives import hashes
root=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '/mnt/data')
pkg=types.ModuleType('review_target');pkg.__path__=[];pkg.__version__='test';sys.modules[pkg.__name__]=pkg
for name,attrs in [('errors',{'ManagerError':type('ManagerError',(Exception,),{})}),('net',{'Network':object,'NotPublished':type('NotPublished',(Exception,),{})}),('platforms',{'Paths':object,'protect':lambda p:None,'unprotect':lambda p:None,'remove_tree':lambda p:None})]:
 m=types.ModuleType('review_target.'+name);m.__dict__.update(attrs);sys.modules[m.__name__]=m
def load(name,path):
 s=importlib.util.spec_from_file_location('review_target.'+name,path);m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m);return m
p=load('openpgp',root/'openpgp(1).py');m=load('manager',root/'manager.py')
print('Python',sys.version.split()[0]); print('Source digests',*[hashlib.sha256((root/n).read_bytes()).hexdigest() for n in ['openpgp(1).py','manager.py']])
def mpi(n):return n.bit_length().to_bytes(2,'big')+n.to_bytes((n.bit_length()+7)//8,'big')
def pkt(tag,b):return bytes([192+tag,255])+len(b).to_bytes(4,'big')+b
def armor(kind,b):return f'-----BEGIN PGP {kind}-----\n\n'+base64.b64encode(b).decode()+f'\n-----END PGP {kind}-----'
def fixture(k,alg,hid,asset,name):
 nums=k.public_key().public_numbers();params=[nums.n,nums.e] if alg==1 else [nums.parameter_numbers.p,nums.parameter_numbers.q,nums.parameter_numbers.g,nums.y]
 t=int(time.time()).to_bytes(4,'big');kb=b'\x04'+t+bytes([alg])+b''.join(map(mpi,params));fpr=hashlib.sha1(b'\x99'+len(kb).to_bytes(2,'big')+kb).hexdigest().upper();key=armor('PUBLIC KEY BLOCK',pkt(6,kb));text=hashlib.sha256(asset).hexdigest()+'  '+name
 sp=b'\x05\x02'+t+b'\x16\x21\x04'+bytes.fromhex(fpr);head=bytes([4,1,alg,hid])+len(sp).to_bytes(2,'big')+sp;data=text.encode()+head+b'\x04\xff'+len(head).to_bytes(4,'big');h={2:hashes.SHA1(),8:hashes.SHA256(),9:hashes.SHA384(),10:hashes.SHA512()}[hid];digest=hashlib.new(h.name,data).digest()
 if alg==1: vals=[int.from_bytes(k.sign(data,padding.PKCS1v15(),h),'big')]
 else: vals=utils.decode_dss_signature(k.sign(data,h))
 sig=armor('SIGNATURE',pkt(2,head+b'\0\0'+digest[:2]+b''.join(map(mpi,vals))));clear=p.SIGNED_BEGIN+'\nHash: '+h.name.upper()+'\n\n'+text+'\n'+sig
 return clear,key,fpr,text

def reject(label,fn):
 try:fn()
 except (p.SignatureError,m.ManagerError):print(label,'PASS (rejected)')
 else:raise AssertionError(label)
asset=b'test asset';name='rclone-v1.2.3-linux-amd64.zip';rk=rsa.generate_private_key(public_exponent=65537,key_size=2048);dk=dsa.generate_private_key(key_size=1024)
for k,a,h in [(rk,1,8),(rk,1,9),(rk,1,10),(dk,17,2),(dk,17,8)]:
 clear,key,fpr,text=fixture(k,a,h,asset,name);exc='sha1' if h==2 else None
 assert p.verify_clearsigned(clear,key,fpr,hash_exception=exc)==text+'\n'; print('crypto',a,h,'PASS')
 reject('modified signed text',lambda:p.verify_clearsigned(clear.replace(text,'0'+text),key,fpr,hash_exception=exc))
 if h==2:reject('SHA1 without exception',lambda:p.verify_clearsigned(clear,key,fpr))
 manifest={'verification':{'signing_key':{'public_key':key,'fingerprint':fpr,'signature_hash_exception':exc}}};mgr=m.Manager(manifest,types.SimpleNamespace(windows=False),'linux','amd64',net=object())
 assert mgr.verify_files(clear.encode(),name,asset)==hashlib.sha256(asset).hexdigest();print('manager checksum PASS')
 reject('modified asset',lambda:mgr.verify_files(clear.encode(),name,asset+b'x'))
 reject('unsigned prefix',lambda:mgr.verify_files(b'unsigned\n'+clear.encode(),name,asset))
 reject('unsigned suffix',lambda:mgr.verify_files(clear.encode()+b'\nunsigned',name,asset))
# Demonstrate valid apostrophe path produces invalid shell syntax, without executing it.
mgr.manifest={'tool':{'command':'manage-rclone'}}
launcher=mgr.launcher_text(["/tmp/O'Brien/rclone"], 'selfupdate');res=subprocess.run(['sh','-n'],input=launcher,text=True,capture_output=True);print('apostrophe launcher shell syntax exit',res.returncode);assert res.returncode!=0
print('All assertions passed')
