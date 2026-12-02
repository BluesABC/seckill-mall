"""历史游标分页与归属边界，真实SQLite、身份HTTP替身。"""
import json
import pytest
from fastapi import HTTPException
from test_agent import setup,chat,TOKEN


def test_history_paging_and_cursor_ownership(setup):
    make,_=setup
    a=make()
    sid=chat(a)['session_id']
    with a.db() as db:
        for i in range(129):
            db.execute('INSERT INTO turns(session_id,user_text,response,created) VALUES(?,?,?,?)',(sid,str(i),json.dumps({'answer':str(i)}),1))
    first=a.history(sid,TOKEN)
    assert len(first['turns'])==100
    second=a.history(sid,TOKEN,before=int(first['next_before']))
    assert len(second['turns'])==30 and second['next_before'] is None
    assert not {x['id'] for x in first['turns']} & {x['id'] for x in second['turns']}
    with pytest.raises(HTTPException) as error:
        a.history(sid,'Bearer '+'b'*64,before=int(first['next_before']))
    assert error.value.status_code==404
    with pytest.raises(HTTPException):a.history(sid,TOKEN,limit=101)
