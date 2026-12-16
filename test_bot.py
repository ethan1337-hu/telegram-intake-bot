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
if __name__=='__main__': unittest.main()
