import sys,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'scripts'))
import research_bilibili_bas_package as b

def enc_varint(n):
 out=bytearray()
 while True:
  x=n&0x7f; n>>=7
  out.append(x|(0x80 if n else 0))
  if not n:return bytes(out)

def field(num,wire,val):
 if wire==2:return enc_varint(num*8+2)+enc_varint(len(val))+val
 return enc_varint(num*8)+enc_varint(val)

class Bas1107(unittest.TestCase):
 def test_decode_command(self):
  script=b'def text t {\n content = "hello"\n}'
  entry=field(1,0,123)+field(3,0,9)+field(7,2,script)
  raw=field(1,2,entry)
  p=b.parse(raw)
  self.assertEqual(p['entries'],1); self.assertEqual(len(p['commands']),1)
  self.assertEqual(p['commands'][0]['bas_content'],'hello')
  self.assertEqual(p['all_modes'],[9])
 def test_url_required(self):
  args=type('A',(),{'url':'ftp://x','proxy':None,'timeout':30,'output_dir':'x'})()
  with self.assertRaises(ValueError): b.run(args)

if __name__=='__main__':unittest.main()
