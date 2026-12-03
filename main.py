import hashlib
import hmac
import os
import re
import secrets
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, model_validator

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="QOR — Электрондық кітапхана")
admin_sessions = set()

BOOKS = [['Желсіз түнде жарық ай', 'Абай Құнанбайұлы', 'Классика', 'free', 0, 'Айлы түндегі ауыл көрінісі мен екі жастың кездесуі.', 'Желсіз түнде жарық ай,\nСәулесі суда дірілдеп.\nАуылдың жаны — терең сай,\nТасыған өзен күрілдеп.\n\nҚалың ағаш жапырағы\nСыбырласып өзді-өзі.\nКөрінбей жердің топырағы,\nҚұлпырған жасыл жер жүзі.\n\nТау жаңғырып, ән қосып\nҮрген ит пен айтаққа.\nКелмеп пе едің жол тосып\nЖолығуға аулаққа?\n\nТаймаңдамай тамылжып,\nБір суынып, бір ысып.\nДем ала алмай дамыл қып,\nЕлең қағып, бос шошып.\n\nСөз айта алмай бөгеліп,\nДүрсіл қағып жүрегі.\nТұрмап па еді сүйеніп,\nТамаққа кіріп иегі?', '#713e35'], ['Желмен келген хат', 'Айша Нұрлан', 'Проза', 'buy', 790, 'Ауылға оралған қыз ескі хаттан отбасының құпиясын табады.', 'Кешкі жел терезені қақты. Айдана сандықтың түбіндегі хатты ашты. Хатта бір ғана сөйлем бар еді: «Үйге қайт, бақтағы өрік әлі гүлдейді». Ертеңіне ол алғашқы автобусқа отырды.\n\nБақ қақпасының ілгегі бұрынғыдай сықырлады. Өріктің түбінде әжесінің көк орындығы тұр. Үстінде қайшы, кенеп қолғап және жартылай толған себет жатыр.\n\n— Хатымды алдың ба? — деді көрші апай дуалдан басын көтеріп. — Әжең жазып кеткен. Биыл ағаш бірінші рет жеміс берді.\n\nАйдана бір өрікті жарып, сүйегін алақанына салды. Кешке кері қайтатын билетін ауыстырды. Ертең екеуі жаңа көшет отырғызатын болды.', '#285954'], ['Түнгі пойыз', 'Марат Сәрсен', 'Шытырман', 'free', 0, 'Бір билет, бос вагон және жұмбақ бағыт.', 'Пойыз тоқтағанда, терезенің арғы бетінде станса да, жарық та көрінбеді. Жолсерік қалтасынан сарғайған картаны алды. «Қалған жолды жаяу жүресіз», — деді ол.\n\nЖолаушы картаға үңілді. Жіңішке сызық ескі мектепке тіреледі екен. Ол бала кезінде сол мектептің қабырғасына пойыздың суретін салған.\n\nТаң бозарғанда мектептің есігі ашылды. Ішінде бір қыз тақтаға рельс сызып тұрды. «Атам сізді күтті», — деді ол. Үстел үстінде ескі бояулар мен қылқалам жатты. Жолаушы күртесін шешті де, терезесіз вагонға алғашқы терезесін салды. Қыз терезенің ішіне күннің суретін қосты.', '#484575'], ['Аспан картасы', 'Дана Әлім', 'Ғылым', 'free', 0, 'Жұлдыздарды бақылауды бастағысы келетін оқырманға.', 'Аспанды бақылау үшін әуелі жарық аз жерді таңда. Көзің қараңғылыққа үйренгенде Жетіқарақшыны ізде. Оның шеткі екі жұлдызы Темірқазыққа бағыт сілтейді.', '#25475e'], ['Даланың дауысы', 'Ерлан Омар', 'Проза', 'free', 0, 'Далада өскен баланың туған жерге оралуы.', 'Ауылға жеткенде күн ұясына кіріп бара жатты. Ескі көпірден өтіп, ол судың дыбысын тыңдады. Қалада жүргенде осы дыбысты сағынғанын енді түсінді.\n\nКөпірдің астында бір бала телефон ұстап отыр екен. «Өзенді жазып жатырмын. Қыста мұнда дыбыс басқа болады», — деді ол.\n\nЕрлан баланың қасына отырды. Алдымен тек суды естіді. Сосын қамыстың сыбдырын, тақтайдың сықырын, алыстағы қоңырауды ажыратты. Бала жазбаны тоқтатты. «Атын қалай қоямыз?» Ерлан сәл ойланды. «Бүгін», — деді. Осы жолы ауылдың дауысын өзімен бірге алып кететін болды.', '#695035'], ['Көкжиек сыры', 'Сара Есен', 'Шытырман', 'buy', 990, 'Екі дос жоғалған экспедицияның ізіне түседі.', 'Екеуі төбенің басына шыққанда, алыстан жалғыз шам көрінді. Күнделіктегі соңғы белгі сол тұста еді. Сара қалтасындағы компасты шығарып, төменге қарай қадам басты.\n\nШам ескі қораның терезесінде тұрды. Төрдегі сөрелерде жиналған тас пен қағаз қораптар тізіліпті. Бір қораптың сыртында атасының жазуын таныды.\n\nІшінен жоғалған экспедицияның картасын тапты. Қарындашпен белгіленген нүктелер құдықтардың орны екен. Есіктен кірген қария қолындағы шелегін қойды. «Картаны іздегендер көп еді. Құдықтарды іздеген адам аз», — деді ол.\n\nТаң ата екі дос ең жақын нүктеге бет алды. Бұл жолы қолдарында компаспен бірге күрек те бар еді.', '#344d3c']]

EXTRA_BOOKS = [['Сағат шебері', 'QOR редакциясы', 'Әңгіме', 'free', 0, 'Қала сағатының бір минутқа кешігуінің сыры.', 'Мұнарадағы сағат күнде бір минут кешігетін. Жас шебер Әли тісті дөңгелектерін тазалап, тілін туралады. Ертеңіне сағат тағы кешікті.\n\nТаң атпай мұнараға келсе, күзетші тілін ақырын кері бұрып тұр екен. Ол алаңды көрсетті. Арғы беттегі қарт әйел он екі соғылғанда автобусқа мінетін. Жаңа кесте шыққалы аялдамаға бір минут кеш жетеді екен.\n\nӘли сол күні автобус жүргізушісімен сөйлесті. Келесі таңда сағат дәл жүрді. Алаңда жүргізуші әжейдің сөмкесін көтеріп, автобустың есігін ашып тұрды.', '#315456'], ['Қағаз қала', 'QOR редакциясы', 'Қиял-ғажайып', 'free', 0, 'Қағаздан жасалған қалада бір үйге орын жетпей қалады.', 'Мира үстелге қағаз қала тұрғызды. Мектеп, дүкен, тіпті көгілдір субұрқақ та бар. Тек соңғы үйге орын қалмады.\n\nТүнде сыбдыр естілді. Қағаз тұрғындар тар көшеге шығып, үйлерін жылжытып әлек. Мира шам жағып, бос парақты екіге бүктеді де, үстелден терезе алдына көпір салды.\n\nТаңертең көпірдің арғы бетінде жалғыз үй тұрды. Терезесінің алдында қағаздан қиылған екі орындық пайда болыпты. Мира екіншісіне кішкентай қағаз мысық отырғызды.', '#315456'], ['Маяк шамы', 'QOR редакциясы', 'Шытырман', 'free', 0, 'Тұманды түнде жағадағы жарық сөніп қалады.', 'Тұман қоюланғанда маяктың шамы сөнді. Айлаққа оралып келе жатқан қайық моторын өшіріп, күте бастады.\n\nЖөндеуші келгенше Рауан терезеге майшам қойды. Сырттан қараса, оның жарығы екі қадамнан әрі көрінбейді екен. Сонда ол шеберханадан ескі жез қоңырауды алып шықты.\n\nҚайықтағы әкесі үш қысқа дыбысты естіді. Бұл үйде шайға шақырғанда соғылатын ырғақ еді. Ол жауап ретінде ысқырды. Қайық қауіпсіз жерде таңды күтті. Күн шыққанда екеуі маяк басында суып қалған шайды бірге ішті.', '#315456'], ['Тастың күнделігі', 'QOR редакциясы', 'Таным', 'free', 0, 'Өзен жағасындағы жұмыр тастың жолын бақылау.', 'Өзеннен тапқан тасты алақаныңа салып көр. Бір қыры тегіс, екіншісінде жіңішке ақ жолақ бар. Мұндай белгілер тастың неден құралғанын және қандай жол жүргенін зерттеуге көмектеседі.\n\nСу ағызып әкелген тастар бір-біріне үйкеледі. Уақыт өте үшкір қырлары жұмырланады. Екі тастың пішіні ұқсас болса да, олардың тарихы бөлек болуы мүмкін.\n\nБақылау дәптеріңе тастың суретін сал. Түсін, жолақтарын, тапқан жеріңді белгіле. Сосын оны өзенге қайта қой. Дәптеріңде сол күнгі жағалаудың бір парағы қалады.', '#315456'], ['Соңғы кадр', 'QOR редакциясы', 'Әңгіме', 'free', 0, 'Бір кадры қалған фотоаппарат кімді түсіреді?', 'Атасының фотоаппаратында бір кадр қалыпты. Аружан оны ең әдемі көрініске сақтады. Күнбағыс алқабынан өтті, ақ бұлттарды да түсірмеді.\n\nҮйге қайтарда атасы етігінің бауын байлау үшін тоқтады. Қасынан өтіп бара жатқан кішкентай бала да отыра қалып, оның қимылын қайталады. Екеуі бір-біріне қарап күліп жіберді. Сол сәтте фотоаппарат сырт етті.\n\nБір аптадан кейін атасы дайын суретті жақтауға салды. «Мына бала кім?» дегендерге ол: «Бау байлауды бірге үйренген досым», — дейтін болды.', '#315456'], ['Құмдағы бақ', 'QOR редакциясы', 'Табиғат', 'free', 0, 'Құмды ауылда өскен алғашқы көшеттің хикаясы.', 'Самат аулаға үш көшет отырғызды. Біріншісін жел қисайтты, екіншісінің түбін құм басып қалды. Үшіншісі ескі шарбақтың тасасында аман тұрды.\n\nОл қалған екі көшеттің айналасына да қамыстан аласа қоршау тоқыды. Апта сайын қоршаудың түбінде жиналған құмды күреп жүрді. Бір күні құмның арасынан өздігінен шыққан жіңішке өскінді көрді.\n\nКүзде дәптеріне үш ағаштың биіктігін жазды. Төменгі жағына тағы бір жол қосты. «Төртіншісін жел отырғызды».', '#315456']]

@contextmanager
def database():
    conn = sqlite3.connect(os.environ.get("QOR_DB", str(ROOT / "library.db")))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()

with database() as db:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, author TEXT, genre TEXT,
            access TEXT, price INTEGER, description TEXT, content TEXT, color TEXT
        );
        CREATE TABLE IF NOT EXISTS purchases (
            reader TEXT, book INTEGER REFERENCES books(id) ON DELETE CASCADE,
            PRIMARY KEY(reader, book)
        );
        CREATE TABLE IF NOT EXISTS accounts (name TEXT PRIMARY KEY, salt TEXT, digest TEXT, reader TEXT UNIQUE);
        CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY);
    """)
    if db.execute("INSERT OR IGNORE INTO settings VALUES ('seeded')").rowcount:
        db.executemany("INSERT INTO books VALUES (NULL,?,?,?,?,?,?,?,?)", BOOKS)

    db.execute("UPDATE books SET access='free', price=0 WHERE access='sub'")
    if db.execute("INSERT OR IGNORE INTO settings VALUES ('edition2')").rowcount:
        for number, book in enumerate(BOOKS, 1):
            old_title = "Ғылым таппай мақтанба" if number == 1 else book[0]
            db.execute("UPDATE books SET title=?,description=?,content=? WHERE id=? AND title=? AND author=? AND length(content)<250", (book[0],book[5],book[6],number,old_title,book[1]))

    db.execute("CREATE TABLE IF NOT EXISTS readings (book INTEGER REFERENCES books(id) ON DELETE CASCADE, reader TEXT, PRIMARY KEY(book,reader))")
    if db.execute("INSERT OR IGNORE INTO settings VALUES ('new_collection_3')").rowcount:
        db.executemany("INSERT INTO books VALUES (NULL,?,?,?,?,?,?,?,?)", EXTRA_BOOKS)

class Account(BaseModel):
    name: str = Field(min_length=2,max_length=60)
    password: str = Field(min_length=8,max_length=128)

@app.post("/api/account/{action}")
def account(action: Literal["register","login"], data: Account):
    name = data.name.strip().casefold()
    if len(name)<2:
        raise HTTPException(400,"Оқырман атын енгізіңіз")
    with database() as db:
        if action == "register":
            salt = secrets.token_hex(16)
            digest = hashlib.pbkdf2_hmac("sha256",data.password.encode(),bytes.fromhex(salt),310000).hex()
            reader = secrets.token_hex(32)
            try:
                db.execute("INSERT INTO accounts VALUES (?,?,?,?)",(name,salt,digest,reader))
            except sqlite3.IntegrityError:
                raise HTTPException(409,"Бұл атау қолданылуда")
        else:
            row = db.execute("SELECT * FROM accounts WHERE name=?",(name,)).fetchone()
            if not row or not hmac.compare_digest(row["digest"],hashlib.pbkdf2_hmac("sha256",data.password.encode(),bytes.fromhex(row["salt"]),310000).hex()):
                raise HTTPException(401,"Аты немесе құпиясөзі дұрыс емес")
            reader = row["reader"]
        return {"reader":reader}

class Book(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    author: str = Field(min_length=1, max_length=120)
    genre: str = Field(min_length=1, max_length=80)
    access: Literal["free", "buy"]
    price: int = Field(ge=0, le=1_000_000)
    description: str = Field(min_length=1, max_length=500)
    content: str = Field(min_length=1, max_length=200_000)
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")

    @model_validator(mode="after")
    def validate_price(self):
        if (self.price > 0) != (self.access == "buy"):
            raise ValueError("Only individually purchased books have a positive price")
        if any(not value.strip() for value in (self.title, self.author, self.genre, self.description, self.content)):
            raise ValueError("Text fields cannot be blank")
        return self

class Login(BaseModel):
    name: str = Field(min_length=1,max_length=60)
    password: str = Field(max_length=256)

def require_admin(token):
    if token not in admin_sessions:
        raise HTTPException(401, "Әкімші ретінде кіріңіз")

def require_reader(token):
    if not token or not re.fullmatch(r"[a-f0-9]{64}", token):
        raise HTTPException(400, "Оқырман сеансын жаңартыңыз")

def book_row(db, book_id):
    row = db.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Кітап табылмады")
    return row

@app.get("/", include_in_schema=False)
def index():
    page = (ROOT / "index.html").read_text(encoding="utf-8-sig")
    return HTMLResponse(re.sub(r"(?m)^const initialBooks = .*?;$", "const initialBooks = [];", page))

@app.get("/api/catalog")
def catalog(x_reader: str | None = Header(None)):
    with database() as db:
        purchased = {row["book"] for row in db.execute("SELECT book FROM purchases WHERE reader=?", (x_reader,))}
        books = []
        for row in db.execute("SELECT id,title,author,genre,access,price,description,color,(SELECT COUNT(*) FROM readings WHERE book=books.id) AS readers FROM books ORDER BY id"):
            book = dict(row)
            book["readable"] = row["access"] == "free" or row["id"] in purchased
            books.append(book)
        return {"books": books, "totalReaders": db.execute("SELECT COUNT(DISTINCT reader) FROM readings").fetchone()[0]}

@app.get("/api/books/{book_id}/read")
def read(book_id: int, x_reader: str | None = Header(None)):
    with database() as db:
        row = book_row(db, book_id)
        bought = db.execute("SELECT 1 FROM purchases WHERE reader=? AND book=?", (x_reader, book_id)).fetchone()
        if row["access"] == "free" or bought:
            if x_reader and re.fullmatch(r"[a-f0-9]{64}", x_reader):
                db.execute("INSERT OR IGNORE INTO readings VALUES (?,?)",(book_id,x_reader))
            return {"title": row["title"], "author": row["author"], "content": row["content"]}
        raise HTTPException(403, "Бұл кітапқа қолжетімділік қажет")

@app.post("/api/books/{book_id}/purchase")
def purchase(book_id: int, x_reader: str | None = Header(None)):
    require_reader(x_reader)
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        if book_row(db, book_id)["access"] != "buy":
            raise HTTPException(400, "Бұл кітап жеке сатылмайды")
        db.execute("INSERT OR IGNORE INTO purchases VALUES (?,?)", (x_reader, book_id))
    return {"ok": True}

@app.post("/api/admin/login")
def login(data: Login):
    password = os.environ.get("QOR_ADMIN_PASSWORD")
    if data.name.strip() != os.environ.get("QOR_ADMIN_NAME","admin") or not password or not hmac.compare_digest(data.password.encode(), password.encode()):
        raise HTTPException(401, "Құпиясөз дұрыс емес")
    token = secrets.token_urlsafe(32)
    admin_sessions.add(token)
    return {"token": token}

@app.post("/api/admin/logout")
def logout(x_admin: str | None = Header(None)):
    admin_sessions.discard(x_admin)
    return {"ok": True}

@app.get("/api/admin/books/{book_id}")
def admin_book(book_id: int, x_admin: str | None = Header(None)):
    require_admin(x_admin)
    with database() as db:
        return dict(book_row(db, book_id))

@app.post("/api/admin/books", status_code=201)
def create(data: Book, x_admin: str | None = Header(None)):
    require_admin(x_admin)
    with database() as db:
        cur = db.execute("INSERT INTO books VALUES (NULL,:title,:author,:genre,:access,:price,:description,:content,:color)", data.model_dump())
        return {"id": cur.lastrowid}

@app.put("/api/admin/books/{book_id}")
def update(book_id: int, data: Book, x_admin: str | None = Header(None)):
    require_admin(x_admin)
    with database() as db:
        if not db.execute("UPDATE books SET title=:title,author=:author,genre=:genre,access=:access,price=:price,description=:description,content=:content,color=:color WHERE id=:id", data.model_dump() | {"id": book_id}).rowcount:
            raise HTTPException(404, "Кітап табылмады")
    return {"ok": True}

@app.delete("/api/admin/books/{book_id}")
def delete(book_id: int, x_admin: str | None = Header(None)):
    require_admin(x_admin)
    with database() as db:
        if not db.execute("DELETE FROM books WHERE id=?", (book_id,)).rowcount:
            raise HTTPException(404, "Кітап табылмады")
    return {"ok": True}
