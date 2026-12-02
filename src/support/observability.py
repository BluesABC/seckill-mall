"""单进程低基数Prometheus文本指标，线程安全，不接收用户提供的标签。"""
from collections import Counter
from threading import Lock


class Metrics:
    boundaries=(.1,.5,1,5,10,30,60,120)
    def __init__(self):
        self.lock=Lock()
        self.requests=Counter()
        self.failures=Counter()
        self.knowledge_outcomes=Counter()
        self.verification_failures=Counter()
        self.counts=Counter()
        self.sums=Counter()
        self.buckets=Counter()

    def request(self,status):
        with self.lock:self.requests[str(int(status)//100)+'xx']+=1

    def failure(self,kind):
        if kind not in ('business','model','tool'):raise ValueError('invalid failure kind')
        with self.lock:self.failures[kind]+=1

    def knowledge(self,outcome):
        if outcome not in ('accepted','no_match','rejected','verification_unavailable'):raise ValueError('invalid knowledge outcome')
        with self.lock:self.knowledge_outcomes[outcome]+=1

    def observe(self,stage,seconds):
        if stage not in ('request','queue','model','tool','knowledge_search','knowledge_verify'):raise ValueError('invalid metric stage')
        with self.lock:
            self.counts[stage]+=1
            self.sums[stage]+=seconds
            for boundary in self.boundaries:
                if seconds<=boundary:self.buckets[stage,boundary]+=1

    def verification_failure(self,reason):
        if reason not in ('timeout','invalid_evidence','provider_error','unexpected'):raise ValueError('invalid verification failure')
        with self.lock:self.verification_failures[reason]+=1

    def render(self):
        with self.lock:
            lines=['# TYPE mall_support_requests_total counter']
            for status,count in sorted(self.requests.items()):
                lines.append(f'mall_support_requests_total{{status_class="{status}"}} {count}')
            lines.append('# TYPE mall_support_failures_total counter')
            for kind in ('business','model','tool'):
                lines.append(f'mall_support_failures_total{{kind="{kind}"}} {self.failures[kind]}')
            lines.append('# TYPE mall_support_knowledge_total counter')
            for outcome in ('accepted','no_match','rejected','verification_unavailable'):
                lines.append(f'mall_support_knowledge_total{{outcome="{outcome}"}} {self.knowledge_outcomes[outcome]}')
            lines.append('# TYPE mall_support_stage_seconds histogram')
            for reason in ('timeout','invalid_evidence','provider_error','unexpected'):
                lines.append(f'mall_support_knowledge_verification_failures_total{{reason="{reason}"}} {self.verification_failures[reason]}')
            for stage in ('request','queue','model','tool','knowledge_search','knowledge_verify'):
                for bound in self.boundaries:
                    lines.append(f'mall_support_stage_seconds_bucket{{stage="{stage}",le="{bound}"}} {self.buckets[stage,bound]}')
                lines.extend([f'mall_support_stage_seconds_bucket{{stage="{stage}",le="+Inf"}} {self.counts[stage]}',f'mall_support_stage_seconds_count{{stage="{stage}"}} {self.counts[stage]}',f'mall_support_stage_seconds_sum{{stage="{stage}"}} {self.sums[stage]}'])
            return '\n'.join(lines)+'\n'


metrics=Metrics()
