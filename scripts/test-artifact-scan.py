import copy,importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('coverage',Path(__file__).with_name('check-artifact-scan.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Coverage(unittest.TestCase):
 def setUp(self):
  self.packages=[{'Name':name,'Version':version,'Identifier':{'PURL':'pkg:golang/'+name+'@'+version}} for name,version in [('stdlib','v1.27.4'),('one','v1'),('two','v2'),('three','v3')]]
  self.raw={'SchemaVersion':2,'Results':[{'Type':'gobinary','Target':'webhook-automation-service','Packages':self.packages}]}
  self.bom={'bomFormat':'CycloneDX','components':[{'purl':p['Identifier']['PURL']} for p in self.packages]}
 def test_actual_compiled_inventory(self):self.assertTrue(m.verify(self.raw,self.bom)['accepted'])
 def test_empty_scan(self):
  for value in ({'SchemaVersion':2},{'SchemaVersion':2,'Results':[]}):
   with self.assertRaises(ValueError):m.verify(value,self.bom)
 def test_wrong_binary(self):
  self.raw['Results'][0]['Target']='some-other-binary'
  with self.assertRaises(ValueError):m.verify(self.raw,self.bom)
 def test_old_compiler(self):
  self.packages[0]['Version']='v1.27.3'
  with self.assertRaises(ValueError):m.verify(self.raw,self.bom)
 def test_empty_or_incomplete_sbom(self):
  for components in ([],self.bom['components'][:3],[{'purl':'other'}]*4):
   with self.assertRaises(ValueError):m.verify(self.raw,{'bomFormat':'CycloneDX','components':components})
 def test_high_secret(self):
  for field,value in [('Secrets',[{}]),('Vulnerabilities',[{'Severity':'HIGH'}])]:
   raw=copy.deepcopy(self.raw);raw['Results'][0][field]=value
   with self.assertRaises(ValueError):m.verify(raw,self.bom)
 def test_exact_local_replace_has_named_sbom_component(self):
  self.packages.append({'Name':'./third_party/go-rancher','Identifier':{'UID':'local'}})
  self.bom['components'].append({'name':'./third_party/go-rancher','type':'library'})
  self.assertTrue(m.verify(self.raw,self.bom)['accepted'])
 def test_unknown_or_missing_local_replace_is_rejected(self):
  for name in ('./third_party/go-rancher','./other'):
   raw=copy.deepcopy(self.raw);raw['Results'][0]['Packages'].append({'Name':name})
   with self.assertRaises(ValueError):m.verify(raw,self.bom)
if __name__=='__main__':unittest.main()
