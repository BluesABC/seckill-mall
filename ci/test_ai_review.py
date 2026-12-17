"""Review output validation and bounded diff handling."""
import json
import unittest
from unittest.mock import patch
import ai_review

class ReviewTests(unittest.TestCase):
    def test_rejects_findings_for_unknown_file(self):
        diff=b"--- a/a.py\n+++ b/a.py\n+pass\n"
        findings=[{"severity":"high","path":"a.py","evidence":"bug","fix":"fix"},
                  {"severity":"high","path":"unrelated.py","evidence":"invented","fix":"fix"}]
        answer={"summary":"review","findings":findings}
        response={"choices":[{"message":{"content":json.dumps(answer)}}]}
        with patch.object(ai_review,"request",return_value=json.dumps(response).encode()):
            summary, accepted, clipped=ai_review.review(diff,"test-key")
        self.assertEqual(accepted, findings[:1])
        self.assertFalse(clipped)

    def test_large_diff_is_explicitly_partial(self):
        answer={"summary":"review","findings":[]}
        response={"choices":[{"message":{"content":json.dumps(answer)}}]}
        with patch.object(ai_review,"request",return_value=json.dumps(response).encode()) as call:
            summary, findings, clipped=ai_review.review(b"x"*(ai_review.DIFF_LIMIT+1),"test-key")
        self.assertTrue(clipped)
        payload=call.call_args.args[2]
        self.assertTrue(json.loads(payload["messages"][1]["content"])["truncated"])
        self.assertIn("first portion",ai_review.render(summary,findings,clipped))

    def test_summary_escapes_markup(self):
        result=ai_review.render("![image](https://example.com) <script>",[],False)
        self.assertNotIn("![image]",result)
        self.assertNotIn("<script>",result)

if __name__=="__main__":
    unittest.main()
