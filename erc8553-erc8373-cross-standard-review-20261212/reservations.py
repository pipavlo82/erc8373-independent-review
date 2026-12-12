"""The stored object is an opaque dummy response. No one-time signatures are computed."""
import sqlite3,tempfile,hashlib,shutil,threading
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
def reserve(path,key,i,msg):
    with closing(sqlite3.connect(path,timeout=20)) as db,db:
        db.execute('CREATE TABLE IF NOT EXISTS claims (key TEXT, idx INTEGER, msg TEXT, PRIMARY KEY(key,idx))')
        db.execute('PRAGMA synchronous=FULL')
        try:db.execute('INSERT INTO claims VALUES (?,?,?)',(key,i,msg))
        except sqlite3.IntegrityError:return False
    return True
def run():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        shared=root/'shared.db'
        reserve(shared,'setup',0,'init')
        barrier=threading.Barrier(8)
        def attempt(i):
            barrier.wait(timeout=12)
            return reserve(shared,'A',0,'request'+str(i))
        with ThreadPoolExecutor(max_workers=8) as pool:
            n=sum(pool.map(attempt,range(8)))
        live=root/'live.db';cache=root/'payload'
        reserve(live,'setup',0,'init')
        for dest in ['backup','clone']:shutil.copyfile(live,root/dest)
        spend=reserve(live,'A',0,'intent')
        answer=b'SYNTHETIC-RESPONSE\x00\xfe'
        cache.write_bytes(answer)
        before=hashlib.sha256(answer).hexdigest()
        again=reserve(live,'A',0,'intent')
        exact=cache.read_bytes()==answer
        fee=reserve(live,'A',0,'fee-replacement')
        cache.unlink()
        lost=reserve(live,'A',0,'new-intent')
        copied=[reserve(root/k,'A',0,'other') for k in ['backup','clone']]
        new=reserve(live,'B',1,'new')
        aba=reserve(live,'A',0,'A2')
        weak=[reserve(root/'weak',label,0,'request') for label in ['A0','A2']]
        shared_restore=reserve(shared,'A',0,'restored')
        if (n,spend,again,exact,fee,lost,copied,new,aba,weak,shared_restore)!=(1,True,False,True,False,False,[True,True],True,False,[True,True],False):
            raise ValueError('allocator control failed')
        return dict(workers=8,single_shared_ledger_successes=n,initial_allocation=spend,reserve_again=again,identical_retransmission=exact,opaque_bytes_sha256=before,fee_change_new_allocation=fee,allocation_after_loss=lost,backup_and_clone_allocations=copied,fresh_B=new,return_to_spent_A=aba,generation_only_allocations=weak,restored_with_shared_ledger=shared_restore,one_time_signatures=0,hardware='NOT_ESTABLISHED')
