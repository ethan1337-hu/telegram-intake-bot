"""Демо-бот для записи в фотостудию. Python 3.10+, стандартная библиотека."""
import json, os, re, secrets, sqlite3, urllib.request

PACKAGES = {'portrait':'Портрет · 3 500 ₽', 'family':'Семейная съёмка · 5 500 ₽', 'content':'Контент-съёмка · 6 500 ₽'}
SLOTS = {'morning':'Будни · 10:00–13:00','afternoon':'Будни · 15:00–19:00','weekend':'Выходные · 11:00–17:00'}
def options(data): return [[{'text':v,'callback_data':k}] for k,v in data.items()]
def msg(text, keyboard=None):
    return {'text':text, **({'reply_markup':{'inline_keyboard':keyboard}} if keyboard else {})}

class Studio:
    def __init__(self, path='studio.sqlite3'):
        self.db=sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS progress (chat INTEGER PRIMARY KEY, step TEXT, package TEXT, slot TEXT, handle TEXT, ref TEXT);
        CREATE TABLE IF NOT EXISTS requests (ref TEXT PRIMARY KEY, chat INTEGER, package TEXT, slot TEXT, handle TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
        """)
    def start(self,chat):
        self.db.execute("INSERT OR REPLACE INTO progress VALUES (?, 'package', NULL, NULL, NULL, ?)", (chat,secrets.token_hex(4).upper())); self.db.commit()
        return msg('Привет! Это Фокус. Выберите формат съёмки:',options(PACKAGES))
    def query(self,chat, action, callback=False):
        if not callback and action.strip().partition(' ')[0].partition('@')[0] in ('/start','/cancel'):
            return self.start(chat)
        row=self.db.execute('SELECT step,package,slot,handle,ref FROM progress WHERE chat=?',(chat,)).fetchone()
        if not row: return self.start(chat)
        step, package, slot, handle, ref=row
        if callback and step=='package' and action in PACKAGES:
            self.db.execute("UPDATE progress SET step='slot',package=? WHERE chat=?",(action,chat)); self.db.commit()
            return msg('Когда вам удобно? Координатор подтвердит точное время.',options(SLOTS))
        if callback and step=='slot' and action in SLOTS:
            self.db.execute("UPDATE progress SET step='handle',slot=? WHERE chat=?",(action,chat)); self.db.commit()
            return msg('Как с вами связаться? Введите имя пользователя в Telegram, например @demo_user.')
        if not callback and step=='handle':
            if not re.fullmatch(r'@[a-zA-Z][a-zA-Z0-9_]{4,31}',action.strip()):
                return msg('Проверьте имя пользователя: пример @demo_user. Или /cancel, чтобы начать заново.')
            handle=action.strip()
            self.db.execute("UPDATE progress SET step='confirm',handle=? WHERE chat=?",(handle,chat)); self.db.commit()
            return msg(f'Проверьте заявку:\n{PACKAGES[package]}\n{SLOTS[slot]}\nКонтакт: {handle}',[[{'text':'Отправить заявку','callback_data':'submit'}],[{'text':'Начать заново','callback_data':'reset'}]])
        if callback and step=='confirm' and action=='reset': return self.start(chat)
        if callback and step=='confirm' and action=='submit':
            with self.db:
                self.db.execute('INSERT OR IGNORE INTO requests(ref,chat,package,slot,handle) VALUES (?,?,?,?,?)',(ref,chat,package,slot,handle))
                self.db.execute("UPDATE progress SET step='done' WHERE chat=?",(chat,))
            return msg(f'Заявка {ref} принята. Это не бронь: координатор напишет, чтобы подтвердить время.')
        if step=='done': return msg(f'Заявка {ref} уже принята. Новая заявка: /start.')
        return msg('Используйте кнопки в последнем сообщении. Начать заново: /start.')

def run():
    token=os.environ.get('BOT_TOKEN')
    if not token: raise SystemExit('Для запуска в Telegram задайте BOT_TOKEN; локальное демо: preview.html')
    studio=Studio(os.environ.get('STUDIO_DB','studio.sqlite3'))
    def api(method, data):
        url=f'https://api.telegram.org/bot{token}/{method}'
        req=urllib.request.Request(url,json.dumps(data).encode(),{'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(req,timeout=40) as response:
                return json.load(response)['result']
        except (OSError,ValueError,KeyError) as err:
            raise RuntimeError(f'Telegram API: {method}: {type(err).__name__}') from None
    offset=0
    while True:
        for u in api('getUpdates',{'offset':offset,'timeout':25,'allowed_updates':['message','callback_query']}):
            offset=u['update_id']+1
            if 'callback_query' in u:
                q=u['callback_query']; api('answerCallbackQuery',{'callback_query_id':q['id']})
                if 'message' in q and q['message']['chat']['type']=='private':
                    chat=q['message']['chat']['id']; api('sendMessage',{'chat_id':chat,**studio.query(chat,q.get('data',''),True)})
            if 'message' in u and u['message']['chat']['type']=='private' and 'text' in u['message']:
                m=u['message']; chat=m['chat']['id']; api('sendMessage',{'chat_id':chat,**studio.query(chat,m['text'])})

if __name__=='__main__': run()
