"""验证限时安全适用性判断的代码边界；不是通用漏洞可达性分析器。"""
from datetime import date,datetime
import json
from pathlib import Path
import re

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

if __name__=='__main__':print('Security exception scope verified; source files='+str(check()))
