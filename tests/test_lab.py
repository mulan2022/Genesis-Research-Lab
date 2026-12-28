import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


class LabTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=BASE)
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "example lab"
        self.state = self.path / ".genesis"
        self.env = dict(
            os.environ,
            PYTHONDONTWRITEBYTECODE="1",
            PYTHONUTF8="1",
            GENESIS_PROJECT=str(self.path),
        )
        self.env.pop("GENESIS_GROUP_MEMBER", None)

    def cmd(self, *args, ok=True):
        p = subprocess.run(
            [sys.executable, "-m", "genesis_lab", *args],
            capture_output=True,
            cwd=BASE,
            env=self.env,
            encoding="utf8",
        )
        self.assertEqual(p.returncode == 0, ok, p.stderr)
        return p.stdout

    def init(self, t="forecast"):
        self.cmd("init", str(self.path), "--template", t)
        return self.path / "lab.toml"

    def test_ephemeral_work_and_mention(self):
        self.init()
        probe = """
import json, os, uuid
from unittest.mock import MagicMock, patch
from genesis_lab import group_sync as sync, group_chat as chat, group_fork as fork
from genesis_lab.settings import STATE, write

folder = STATE / 'rounds/0016'
work = folder / 'work/06-phd'
task = dict(role='phd', phase='execute', instruction='paired controls')
write(work / 'input.json', task)
access = dict(member='phd', model=None, sandbox='workspace-write', effort='high')
with patch.object(sync,'Client') as client:
    rpc = client.return_value.rpc
    rpc.side_effect = [{}, {'thread': {'ephemeral': False, 'id': 'unexpected'}}]
    try:
        sync.work(None, 'execute', work, b'task', access, chat.STORE)
        raise AssertionError('accepted non-ephemeral session')
    except fork.ForkError as exc:
        assert str(exc)=='persistent_work_thread'
    assert rpc.call_count == 2 and rpc.call_args.kwargs['ephemeral'] is True

tid = str(uuid.uuid4())
chat.register('phd', tid, 'execute', os.getpid(), work=work)
with chat.db() as c:
    source = chat.current(c, 'phd')
assert json.loads(fork.work_context(source, chat.STORE)) == {'task':task}
chat.finish(tid)
write(folder / 'receipts/06-phd.json', dict(task,report={'summary':'controls done'}))
with patch.object(fork, 'server') as server:
    client = server.return_value.__enter__.return_value
    client.rpc.side_effect = [
        dict(thread=dict(id='new',ephemeral=True),sandbox=dict(type='readOnly',networkAccess=False)),
        dict(turn=dict(id='reply')), {}
    ]
    fork.reply('mention', source, cwd=chat.STORE)
    start, turn, end = client.rpc.call_args_list
    assert start.args==('thread/start',) and start.kwargs['ephemeral'] is True
    assert start.kwargs['sandbox']=='read-only' and 'threadId' not in start.kwargs
    assert turn.kwargs['threadId']=='new'
    assert 'controls done' in turn.kwargs['input'][0]['text']
for invalid in [dict(source,member='phdb'),dict(source,step='../06-phd')]:
    try:
        fork.work_context(invalid, chat.STORE)
        raise AssertionError('borrowed another context')
    except fork.ForkError:
        pass
"""
        subprocess.run(
            [sys.executable, "-c", probe], cwd=BASE, env=self.env, check=True
        )

    def test_personal_journals(self):
        self.init()
        probe = """
import json
from unittest.mock import MagicMock, patch
from genesis_lab import backend, personal, group_chat as chat
from genesis_lab.settings import STATE, write, read, ROLES

def receipt(who, number, key, marker):
    path = STATE / 'rounds' / f'{number:04d}' / 'receipts' / (key+'.json')
    report = personal.Report(dict(summary='study', decision='record', evidence=[],
        limits=[], sources=[], helpers=[], alerts=[], next='test',
        personal_note=dict(experience=marker, lesson='lesson', idea='idea')), [])
    write(path,dict(role=who, key=key, name=chat.name(who), at='now',
                    phase='proposal', report=report))
    return path,report

for i,who in enumerate(ROLES):
    path,report=receipt(who,1,'03-'+who,'private-'+who+'!')
    personal.remember(path, report)
    assert 'personal_note' not in read(path)['report']
old,_=receipt('phd',2,'03-phd','never-persist-this')
for n in range(3,11):
    path,report=receipt('phd',n,'03-phd','new')
    personal.remember(path,report)
assert personal.backfill()==personal.backfill()
assert personal.backfill()['phd']==10
assert 'never-persist-this' not in str(personal.recall('phd','proposal','第2轮'))
cards=personal.recall('phd','proposal','第1轮')
assert cards[0]['round']==10 and len(cards)==5 and 'private-phd!' in str(cards)
assert 'private-phdb!' not in str(cards)
book=list(personal.journal(STATE,'phd'))
assert len(book)==10 and book[0]['round']==10 and book[-1]['round']==1
assert book[-1]['reflection']['experience']=='private-phd!'
assert not book[-2]['reflection'] and 'private-phdb!' not in str(book)
assert all(not {'source','sha256','recalled'} & row.keys() for row in book)
assert not personal.recall('fellow-0123456789ab','helper','')
with chat.db() as c:
    chat.post(c,'phd','contrast test A')
    chat.post(c,'phdb','contrast test B')
    assert [m['text'] for m in chat.own_messages(c,'phd','contrast')]==['contrast test A']

def stream(proc, stage, cwd, prompt, access):
    assert access['journal']
    who=access['member']
    found=[r for r in ROLES if 'private-'+r+'!' in prompt.decode()]
    assert found==([] if who in chat.BLIND else [who]),(who,found)
    assert 'private-' not in (cwd/'input.json').read_text()
    text=json.dumps(dict(report,personal_note=dict(idea='challenge')))
    events=[dict(item=dict(type='agent_message',text=text)),dict(type='turn.completed',usage={})]
    return bytes(chr(10).join(map(json.dumps,events)), 'utf8'), b''
with patch.object(backend, 'executable', return_value='mock'), patch.object(
    backend.subprocess, 'Popen'), patch.object(backend.watchdog_run,'watch'), patch.object(
    backend.group_sync, 'stream', side_effect=stream):
    for who in ROLES:
        result=backend.model_call(dict(role=who,phase='proposal',project=dict(question='第1轮'),
                 inputs={}),STATE/'sandbox'/who,settings=dict(backend='codex'))
        assert result.note['idea']=='challenge' and 'personal_note' not in result
        assert bool(result.refs)==(who not in chat.BLIND)
path.write_text('{}')
assert personal.recall('phd','proposal','')[0]['round']==9
"""
        subprocess.run(
            [sys.executable, "-c", probe], cwd=BASE, env=self.env, check=True
        )

    def test_two_rounds(self):
        from genesis_lab.insights import build

        self.init()
        self.cmd("run", "--rounds", "2")
        history = build(self.state)["rounds"]
        self.assertEqual(len(history), 2)
        for row in history:
            self.assertFalse(row["issues"])
            self.assertTrue(row["verified"])
            self.assertEqual(len(row["steps"]), 17)
        first = self.state / "rounds/0001"
        self.assertEqual(len(list((first / "receipts").glob("*.json"))), 17)
        self.assertEqual(len(json.loads((first / "meeting.json").read_text("utf8"))), 5)
        draft = (first / "draft.md").read_text("utf8")
        self.assertIn("+0.0988", draft)
        self.assertIn("-0.1923", draft)
        self.assertIn("MAE", self.cmd("recall", "MAE"))
        self.assertTrue(
            json.loads((self.state / "rounds/0002/plan.json").read_text("utf8"))[
                "memory"
            ]
        )

    def test_other_field(self):
        self.init("corpus")
        self.cmd("run")
        report = (self.state / "latest.md").read_text("utf8")
        self.assertIn("7/26", report)
        self.assertIn("1/24", report)
        self.assertNotIn("MAE", report)

    def test_no_overwrite_or_implicit_live(self):
        self.init("blank")
        self.cmd("init", str(self.path), ok=False)
        self.cmd("run", ok=False)
        self.assertFalse((self.state / "rounds").exists())

    def test_pause_and_resume(self):
        self.init()
        self.cmd("pause")
        self.assertIn("paused", self.cmd("run"))
        self.assertFalse((self.state / "rounds").exists())
        self.cmd("resume")
        self.assertIn("complete", self.cmd("run"))

    def adapter(self):
        cfg = self.init("blank")
        cfg.write_text(
            cfg.read_text("utf8").replace(
                'backend = "codex"',
                'backend = "command"\ncommand = '
                + json.dumps([sys.executable, "{project}/paired.py"]),
            ),
            encoding="utf8",
        )
        script = self.path / "paired.py"
        shutil.copyfile(BASE / "examples/paired.py", script)
        shutil.copyfile(BASE / "examples/pairs.csv", self.path / "materials/pairs.csv")
        return script

    def intercept(self, script, handler):
        # Exercise the actual adapter protocol independent of its implementation.
        script.rename(self.path / "original.py")
        script.write_text(
            "import io,json,sys,runpy\nfrom pathlib import Path\n"
            "payload=sys.stdin.read()\nrequest=json.loads(payload)\n"
            "phase=request['phase']\n" + handler + "\n"
            "sys.stdin=io.StringIO(payload)\n"
            "runpy.run_path(str(Path(__file__).with_name('original.py')))\n",
            encoding="utf8",
        )

    def test_adapter_and_blindness(self):
        script = self.adapter()
        self.intercept(
            script,
            """if phase=='review':
    assert set(request['inputs'])=={'findings','submissions'}
    assert not {'memory','previous_decisions','chat'} & request.keys()
    Path('checked').touch()""",
        )
        self.cmd("run", "--live")
        report = (self.state / "latest.md").read_text("utf8")
        self.assertIn("mean change = 4", report)
        self.assertIn("median change = 1", report)
        self.assertIn("differences verified", report)
        self.assertTrue((self.state / "rounds/0001/work/07-review/checked").exists())

    def test_mentor_veto(self):
        script = self.adapter()
        self.intercept(
            script,
            """if phase=='gate':
    print(json.dumps(dict(summary='Stop test',decision='stop',next='',limits=[],sources=[],helpers=[],alerts=[],evidence=[])))
    sys.exit(0)""",
        )
        self.cmd("run", "--live", "--rounds", "2")
        self.assertFalse((self.state / "rounds/0002").exists())
        self.assertFalse((self.state / "rounds/0001/work/06-phd").exists())
        self.assertIn("stop", (self.state / "latest.md").read_text("utf8"))

    def test_resume_preserves_completed_work_and_checks_inputs(self):
        script = self.adapter()
        original = script.read_text("utf8")
        self.intercept(
            script,
            """if phase=='execute':
    raise ValueError('interruption')""",
        )
        self.cmd("run", "--live", ok=False)
        gate = self.state / "rounds/0001/receipts/04-gate.json"
        stamp = gate.stat().st_mtime_ns
        self.cmd("run", "--live", ok=False)
        material = self.path / "materials/pairs.csv"
        saved = material.read_bytes()
        material.write_text("changed", encoding="utf8")
        self.cmd("run", "--live", "--retry", ok=False)
        material.write_bytes(saved)
        script.write_text(original, encoding="utf8")
        self.cmd("run", "--live", "--retry")
        self.assertEqual(stamp, gate.stat().st_mtime_ns)
        self.assertIn("complete", (self.state / "latest.md").read_text("utf8"))

    def test_untrusted_message_never_calls_external_adapter(self):
        self.init()
        probe = """from genesis_lab import group_chat as g
import os,uuid
with g.db() as c:
    mid=g.post(c,'owner','@林序 @叶澄 hello',nonce='one')
    assert g.post(c,'owner','@林序 @叶澄 hello',nonce='one')==mid
tid=str(uuid.uuid4())
g.register('phd',tid,'execute',os.getpid())
g.finish(tid)
with g.db() as c:c.execute("update work_threads set started=started-3")
def answer(*a,**kw):
    with g.db() as c:g.post(c,'owner','concurrent')
    return {'text':'reply'}
assert g.deliver(model=answer)
with g.db() as c:
    assert g.position(c,'phd')==0 and g.position(c,'phd','branch')==mid
    assert len(g.unread(c,'phd'))==3
    assert g.history(c)[-1]['reply']==mid
"""
        subprocess.run(
            [sys.executable, "-c", probe], cwd=BASE, env=self.env, check=True
        )


if __name__ == "__main__":
    unittest.main()
