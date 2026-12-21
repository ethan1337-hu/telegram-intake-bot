import os,tempfile,unittest
from bot import Studio
class TestStudio(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=os.path.join(self.tmp.name,'sample.db')
        self.s=Studio(self.path)
    def tearDown(self):
        self.s.db.close(); self.tmp.cleanup()
    def test_booking_and_duplicate(self):
        s=self.s
        self.assertIn('формат',s.query(1,'/start')['text'])
        self.assertIn('удобно',s.query(1,'portrait',True)['text'])
        self.assertIn('связаться',s.query(1,'morning',True)['text'])
        self.assertIn('Проверьте имя',s.query(1,'bad')['text'])
        self.assertIn('@demo_user',s.query(1,'@demo_user')['text'])
        self.assertIn('не бронь',s.query(1,'submit',True)['text'])
        self.assertIn('уже принята',s.query(1,'submit',True)['text'])
        self.assertEqual(s.db.execute('select package,slot,handle from requests').fetchall(),[('portrait','morning','@demo_user')])
        backup=Studio(self.path)
        self.assertIn('уже принята',backup.query(1,'anything')['text']); backup.db.close()
    def test_cancel_keeps_other_chat_separate(self):
        s=self.s; s.query(1,'/start'); s.query(1,'family',True)
        s.query(2,'/start')
        self.assertIn('последнем',s.query(2,'morning',True)['text'])
        self.assertIn('формат',s.query(1,'/cancel')['text'])
        self.assertEqual(s.db.execute('select count(*) from requests').fetchone()[0],0)
    def test_operator_and_private_status(self):
        s=self.s
        for action,cb in [('/start',False),('portrait',True),('morning',True),('@demo_user',False),('submit',True)]:
            s.query(1,action,cb)
        ref,_,_,initial=s.operator_queue()[0]
        self.assertEqual(initial,'new')
        self.assertEqual(s.query(2,f'/status {ref}')['text'],'Заявка не найдена.')
        self.assertNotIn('@demo_user',str(s.operator_queue()))
        self.assertTrue(s.operator_set_status(ref,'contacted'))
        self.assertIn('в работе',s.query(1,f'/status {ref.lower()}')['text'])
        self.assertTrue(s.operator_set_status(ref,'confirmed'))
        self.assertFalse(s.operator_set_status(ref,'new'))
        s.query(1,'/start')
        self.assertIn('подтверждена',s.query(1,f'/status {ref}')['text'])
    def test_status_migration_preserves_existing_request(self):
        import sqlite3
        old_path=os.path.join(self.tmp.name,'old.db')
        with sqlite3.connect(old_path) as db:
            db.executescript("CREATE TABLE requests (ref TEXT PRIMARY KEY, chat INTEGER, package TEXT, slot TEXT, handle TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP); INSERT INTO requests(ref,chat,package,slot,handle) VALUES ('ABCDEF01',1,'family','weekend','@demo_user');")
        old=Studio(old_path)
        try:
            self.assertEqual(old.operator_queue(),[('ABCDEF01','family','weekend','new')])
        finally:
            old.db.close()
if __name__=='__main__': unittest.main()
