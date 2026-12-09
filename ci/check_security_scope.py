"""验证限时安全适用性判断的代码边界；不是通用漏洞可达性分析器。"""
from datetime import date,datetime
import json
from pathlib import Path
import re
import sys

IDS={'CVE-2026-47884','CVE-2026-47890'}

def check(root=Path('.'),today=None):
    today=today or date.today()
    policy=json.loads((root/'.trivyignore.yaml').read_text(encoding='utf-8'))
    if set(policy)!={'vulnerabilities'}:raise ValueError('Unexpected security suppression category')
    rules=policy['vulnerabilities']
    if len(rules)!=2 or {r['id'] for r in rules}!=IDS:raise ValueError('Unreviewed security exception')
    for rule in rules:
        try:expiry=datetime.strptime(rule['expired_at'],'%Y-%m-%dT%H:%M:%SZ').date()
        except ValueError:raise ValueError('Exception expiry must be RFC3339 UTC for Trivy') from None
        if expiry<today or expiry>date(2027,1,7):raise ValueError('Security assessment expired or extended without review')
        if rule['paths']!=['app/order.jar'] or rule['purls']!=['pkg:maven/org.springframework/spring-webmvc@6.2.19']:
            raise ValueError('Security exception scope widened')
    source=root/'src/order'
    pom=(source/'pom.xml').read_text(encoding='utf-8')
    if '<version>3.5.16</version>' not in pom:raise ValueError('Framework changed; reassess/remove old security exceptions')
    if re.search(r'thymeleaf|freemarker|mustache|groovy-templates|starter-webflux',pom,re.I):
        raise ValueError('View dependency introduced; security assessment invalid')
    forbidden=r'Xslt|ViewResolver|FragmentsRendering|SseEmitter|RenderingResponse|ModelAndView|TEXT_EVENT_STREAM|text/event-stream|@Controller\b|spring\.mvc\.view|spring\.webflux'
    paths=list((source/'src/main').rglob('*.java'))+list((source/'src/main').rglob('*.properties'))+list((source/'src/main').rglob('*.xml'))
    if not paths:raise ValueError('No Java source evidence')
    for path in paths:
        if re.search(forbidden,path.read_text(encoding='utf-8'),re.I):
            raise ValueError('View/SSE feature introduced; security assessment invalid: '+str(path))
    return len(paths)

def enforce_scan(report):
    """按报告中的包名和版本匹配原有两项例外，保留其他所有扫描结果的阻断。"""
    for result in report['Results']:
        target=result['Target'].removeprefix('/')
        for finding in result.get('Vulnerabilities',[]):
            # Trivy 0.77 aggregates Java image findings under Target=Java. This
            # report is used only for the order image whose sole application JAR
            # is /app/order.jar (verified by the image build).
            if (target.split(' (',1)[0] in {'app/order.jar','Java'} and result.get('Type')=='jar'
                    and finding.get('PkgName')=='org.springframework:spring-webmvc'
                    and finding.get('InstalledVersion')=='6.2.19' and finding['VulnerabilityID'] in IDS):
                print('Documented exception:',finding['VulnerabilityID'],target)
            else:
                raise ValueError('Blocking vulnerability: '+finding['VulnerabilityID']+' in '+target)
        if result.get('Secrets'):raise ValueError('Image secret finding in '+target)

if __name__=='__main__':
    print('Security exception scope verified; source files='+str(check()))
    if len(sys.argv)==2:enforce_scan(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')))
