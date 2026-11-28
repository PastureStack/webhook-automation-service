"""Require actual compiled product coverage; an empty scan is never zero CVEs."""
import json,sys
from pathlib import Path

def verify(raw,bom):
    if raw.get('SchemaVersion')!=2 or not isinstance(raw.get('Results'),list):
        raise ValueError('PRODUCT_SCAN_RESULTS_MISSING')
    binaries=[r for r in raw['Results'] if r.get('Type')=='gobinary']
    if len(binaries)!=1 or binaries[0].get('Target','').split('/')[-1]!='webhook-automation-service':
        raise ValueError('EXACT_PRODUCT_BINARY_REQUIRED')
    packages=binaries[0].get('Packages',[])
    if len(packages)<4 or not any(p.get('Name')=='stdlib' and p.get('Version')=='v1.27.4' for p in packages):
        raise ValueError('COMPILED_MODULE_INVENTORY_MISSING')
    if bom.get('bomFormat')!='CycloneDX' or len(bom.get('components',[]))<4:
        raise ValueError('PRODUCT_SBOM_EMPTY')
    modules=[p for p in packages if p.get('Relationship')!='root']
    local=[p for p in modules if not p.get('Identifier',{}).get('PURL')]
    # Trivy represents this repository-local replace as a named local module,
    # without an external package URL. Require its exact SBOM component too.
    for p in local:
        if p.get('Name')!='./third_party/go-rancher' or p.get('Version') or len([c for c in bom['components'] if c.get('name')==p['Name'] and not c.get('purl')])!=1:
            raise ValueError('UNIDENTIFIED_COMPILED_MODULE')
    observed={p['Identifier']['PURL'] for p in modules if p.get('Identifier',{}).get('PURL')}
    components={p.get('purl') for p in bom['components']}
    if not observed<=components:
        raise ValueError('PRODUCT_SBOM_COMPILED_MODULE_MISMATCH')
    if any(r.get('Secrets') or any(v.get('Severity') in ('HIGH','CRITICAL') for v in r.get('Vulnerabilities',[])) for r in raw['Results']):
        raise ValueError('PRODUCT_SECURITY_FINDINGS')
    return {'accepted':True,'compiledModules':len(observed),'compiler':'go1.27.4'}

if __name__=='__main__':
    print(json.dumps(verify(json.loads(Path(sys.argv[1]).read_bytes()),json.loads(Path(sys.argv[2]).read_bytes()))))
