"""
app.py — Faculty Feedback Portal
Run:  python app.py
Open: http://localhost:5000
"""

from flask import Flask, request, jsonify, send_file, Response
import sqlite3, hashlib, os, csv, io

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, "feedback.db")
HTML_FILE = os.path.join(BASE_DIR, "index.html")   # index.html sits beside app.py

app = Flask(__name__)

@app.after_request
def add_cors(r):
    r.headers["Access-Control-Allow-Origin"]  = "*"
    r.headers["Access-Control-Allow-Headers"] = "Content-Type"
    r.headers["Access-Control-Allow-Methods"] = "GET,POST,DELETE,OPTIONS"
    return r

# ── Serve index.html ────────────────────────────────────────────────────
@app.route("/")
def index():
    return send_file(HTML_FILE)

# ── DB helpers ──────────────────────────────────────────────────────────
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def rows(cur): return [dict(r) for r in cur]

def hp(p): return hashlib.sha256(p.encode()).hexdigest()

def ok(data=None, **kw):
    r = {"success": True}
    if data is not None: r["data"] = data
    r.update(kw)
    return jsonify(r)

def err(msg, code=400):
    return jsonify({"success": False, "error": msg}), code

# ── AUTH ────────────────────────────────────────────────────────────────
@app.route("/api/auth/student/verify", methods=["POST","OPTIONS"])
def student_verify():
    if request.method == "OPTIONS": return ok()
    d   = request.json or {}
    sid = d.get("id","").strip().upper()
    pwd = d.get("password","").strip()
    if not sid or not pwd: return err("ID and password required")
    c = get_conn()
    row = c.execute(
        "SELECT s.id,s.name,s.program,s.dept,p.name prog_name,p.sems "
        "FROM students s JOIN programs p ON s.program=p.code "
        "WHERE s.id=? AND s.password=?", (sid, hp(pwd))
    ).fetchone()
    c.close()
    if not row: return err("Invalid Student ID or Password", 401)
    return ok(dict(row))

@app.route("/api/auth/student/login", methods=["POST","OPTIONS"])
def student_login():
    if request.method == "OPTIONS": return ok()
    d   = request.json or {}
    sid = d.get("id","").strip().upper()
    sem = int(d.get("sem", 0))
    if not sid or not sem: return err("ID and semester required")
    c = get_conn()
    stu = c.execute(
        "SELECT s.id,s.name,s.program,s.dept,p.name prog_name,p.sems "
        "FROM students s JOIN programs p ON s.program=p.code WHERE s.id=?", (sid,)
    ).fetchone()
    if not stu: c.close(); return err("Student not found", 404)
    courses = c.execute(
        "SELECT c.code,c.name,c.sem,f.id faculty_id,f.name faculty_name "
        "FROM courses c JOIN faculty f ON c.faculty_id=f.id "
        "WHERE c.program=? AND c.sem=? ORDER BY c.code",
        (stu["program"], sem)
    ).fetchall()
    done = {r["course_code"] for r in c.execute(
        "SELECT course_code FROM feedback WHERE student_id=? AND sem=?", (sid,sem)
    ).fetchall()}
    c.close()
    enrolled = [{**dict(cr), "feedback_given": cr["code"] in done} for cr in courses]
    return ok({**dict(stu), "sem": sem, "enrolled": enrolled})

@app.route("/api/auth/faculty/login", methods=["POST","OPTIONS"])
def faculty_login():
    if request.method == "OPTIONS": return ok()
    d   = request.json or {}
    fid = d.get("id","").strip()
    pwd = d.get("password","").strip()
    if not fid or not pwd: return err("ID and password required")
    c = get_conn()
    row = c.execute(
        "SELECT id,name,dept,email FROM faculty WHERE id=? AND password=?",
        (fid, hp(pwd))
    ).fetchone()
    if not row: c.close(); return err("Invalid Faculty ID or Password", 401)
    courses = c.execute(
        "SELECT code,name,program,sem FROM courses WHERE faculty_id=? ORDER BY program,sem",
        (fid,)
    ).fetchall()
    c.close()
    return ok({**dict(row), "courses": rows(courses)})

@app.route("/api/auth/admin/login", methods=["POST","OPTIONS"])
def admin_login():
    if request.method == "OPTIONS": return ok()
    d   = request.json or {}
    aid = d.get("id","").strip()
    pwd = d.get("password","").strip()
    c = get_conn()
    row = c.execute(
        "SELECT id,name FROM admins WHERE id=? AND password=?", (aid, hp(pwd))
    ).fetchone()
    c.close()
    if not row: return err("Invalid credentials", 401)
    return ok(dict(row))

# ── PROGRAMS ────────────────────────────────────────────────────────────
@app.route("/api/programs")
def get_programs():
    c = get_conn()
    r = rows(c.execute("SELECT * FROM programs ORDER BY code"))
    c.close(); return ok(r)

# ── COURSES ─────────────────────────────────────────────────────────────
@app.route("/api/courses", methods=["GET","POST","OPTIONS"])
def courses():
    if request.method == "OPTIONS": return ok()
    if request.method == "GET":
        prog = request.args.get("program","")
        sem  = request.args.get("sem","")
        q = ("SELECT c.code,c.name,c.program,c.sem,"
             "p.name prog_name,f.id faculty_id,f.name faculty_name "
             "FROM courses c JOIN programs p ON c.program=p.code "
             "JOIN faculty f ON c.faculty_id=f.id WHERE 1=1")
        params=[]
        if prog:  q+=" AND c.program=?"; params.append(prog)
        if sem:   q+=" AND c.sem=?";     params.append(int(sem))
        q+=" ORDER BY c.program,c.sem,c.code"
        c = get_conn()
        r = rows(c.execute(q, params)); c.close(); return ok(r)
    # POST
    d    = request.json or {}
    code = d.get("code","").strip().upper()
    name = d.get("name","").strip()
    prog = d.get("program","").strip()
    fid  = d.get("faculty_id","").strip()
    sem  = int(d.get("sem",0))
    if not all([code,name,prog,fid,sem]): return err("All fields required")
    try:
        c = get_conn()
        c.execute("INSERT INTO courses VALUES(?,?,?,?,?)",(code,name,prog,fid,sem))
        c.commit(); c.close(); return ok({"code":code})
    except sqlite3.IntegrityError: return err("Course code already exists")

@app.route("/api/courses/<code>", methods=["DELETE","OPTIONS"])
def delete_course(code):
    c = get_conn()
    c.execute("DELETE FROM courses WHERE code=?", (code,))
    c.commit(); c.close(); return ok({"deleted":code})

# ── FACULTY ─────────────────────────────────────────────────────────────
@app.route("/api/faculty", methods=["GET","POST","OPTIONS"])
def faculty():
    if request.method == "OPTIONS": return ok()
    if request.method == "GET":
        c = get_conn()
        r = rows(c.execute("SELECT id,name,dept,email FROM faculty ORDER BY id"))
        c.close(); return ok(r)
    d    = request.json or {}
    fid  = d.get("id","").strip()
    name = d.get("name","").strip()
    dept = d.get("dept","").strip()
    mail = d.get("email","").strip()
    pwd  = d.get("password","").strip()
    if not all([fid,name,dept,mail,pwd]): return err("All fields required")
    try:
        c = get_conn()
        c.execute("INSERT INTO faculty VALUES(?,?,?,?,?)",(fid,name,dept,mail,hp(pwd)))
        c.commit(); c.close(); return ok({"id":fid})
    except sqlite3.IntegrityError: return err("Faculty ID or email already exists")

@app.route("/api/faculty/<fid>", methods=["DELETE","OPTIONS"])
def del_faculty(fid):
    c = get_conn()
    c.execute("DELETE FROM faculty WHERE id=?", (fid,))
    c.commit(); c.close(); return ok({"deleted":fid})

@app.route("/api/faculty/<fid>/stats")
def faculty_stats(fid):
    c = get_conn()
    overall = c.execute(
        "SELECT COUNT(*) total,"
        "ROUND(AVG(teaching),2) avg_teaching,ROUND(AVG(knowledge),2) avg_knowledge,"
        "ROUND(AVG(communication),2) avg_communication,ROUND(AVG(punctuality),2) avg_punctuality,"
        "ROUND(AVG(interaction),2) avg_interaction,"
        "ROUND(AVG((teaching+knowledge+communication+punctuality+interaction)/5.0),2) overall "
        "FROM feedback WHERE faculty_id=?", (fid,)
    ).fetchone()
    by_course = rows(c.execute(
        "SELECT c.code,c.name,COUNT(*) responses,"
        "ROUND(AVG((f.teaching+f.knowledge+f.communication+f.punctuality+f.interaction)/5.0),2) avg "
        "FROM feedback f JOIN courses c ON f.course_code=c.code "
        "WHERE f.faculty_id=? GROUP BY f.course_code", (fid,)
    ))
    comments = rows(c.execute(
        "SELECT f.comment,f.created_at,c.code course_code "
        "FROM feedback f JOIN courses c ON f.course_code=c.code "
        "WHERE f.faculty_id=? AND f.comment!='' ORDER BY f.created_at DESC LIMIT 20", (fid,)
    ))
    trend = rows(c.execute(
        "SELECT ROUND(AVG((teaching+knowledge+communication+punctuality+interaction)/5.0),2) avg,"
        "date(created_at) day FROM feedback WHERE faculty_id=? GROUP BY day ORDER BY day", (fid,)
    ))
    c.close()
    return ok({"overall":dict(overall),"by_course":by_course,"comments":comments,"trend":trend})

# ── FEEDBACK ────────────────────────────────────────────────────────────
@app.route("/api/feedback", methods=["GET","POST","OPTIONS"])
def feedback():
    if request.method == "OPTIONS": return ok()
    if request.method == "POST":
        d = request.json or {}
        keys = ["student_id","faculty_id","course_code",
                "teaching","knowledge","communication","punctuality","interaction","sem"]
        for k in keys:
            if k not in d: return err(f"Missing: {k}")
        for k in ["teaching","knowledge","communication","punctuality","interaction"]:
            if not 1<=int(d[k])<=5: return err(f"{k} must be 1-5")
        try:
            c = get_conn()
            c.execute(
                "INSERT INTO feedback(student_id,faculty_id,course_code,teaching,knowledge,"
                "communication,punctuality,interaction,comment,sem) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (d["student_id"],d["faculty_id"],d["course_code"],
                 int(d["teaching"]),int(d["knowledge"]),int(d["communication"]),
                 int(d["punctuality"]),int(d["interaction"]),d.get("comment",""),int(d["sem"]))
            )
            c.commit(); c.close(); return ok({"message":"Feedback submitted"})
        except sqlite3.IntegrityError:
            return err("Feedback already submitted for this course",409)
    # GET
    fid  = request.args.get("faculty_id","")
    sid  = request.args.get("student_id","")
    code = request.args.get("course_code","")
    q = ("SELECT f.id,f.student_id,s.name student_name,f.faculty_id,fac.name faculty_name,"
         "f.course_code,c.name course_name,f.teaching,f.knowledge,f.communication,"
         "f.punctuality,f.interaction,f.comment,f.sem,f.created_at,"
         "ROUND((f.teaching+f.knowledge+f.communication+f.punctuality+f.interaction)/5.0,2) overall "
         "FROM feedback f JOIN students s ON f.student_id=s.id "
         "JOIN faculty fac ON f.faculty_id=fac.id JOIN courses c ON f.course_code=c.code WHERE 1=1")
    params=[]
    if fid:  q+=" AND f.faculty_id=?";  params.append(fid)
    if sid:  q+=" AND f.student_id=?";  params.append(sid)
    if code: q+=" AND f.course_code=?"; params.append(code)
    q+=" ORDER BY f.created_at DESC"
    c = get_conn()
    r = rows(c.execute(q,params)); c.close(); return ok(r)

# ── ADMIN ───────────────────────────────────────────────────────────────
@app.route("/api/admin/summary")
def admin_summary():
    c = get_conn()
    counts = {
        "students": c.execute("SELECT COUNT(*) FROM students").fetchone()[0],
        "faculty":  c.execute("SELECT COUNT(*) FROM faculty").fetchone()[0],
        "courses":  c.execute("SELECT COUNT(*) FROM courses").fetchone()[0],
        "feedback": c.execute("SELECT COUNT(*) FROM feedback").fetchone()[0],
        "programs": c.execute("SELECT COUNT(*) FROM programs").fetchone()[0],
    }
    rankings = rows(c.execute(
        "SELECT fac.id,fac.name,fac.dept,COUNT(f.id) total_reviews,"
        "ROUND(AVG((f.teaching+f.knowledge+f.communication+f.punctuality+f.interaction)/5.0),2) avg_rating "
        "FROM faculty fac LEFT JOIN feedback f ON fac.id=f.faculty_id "
        "GROUP BY fac.id ORDER BY avg_rating DESC"
    ))
    prog_stats = rows(c.execute(
        "SELECT p.code,p.name,p.sems,"
        "COUNT(DISTINCT c.code) courses,COUNT(DISTINCT s.id) students,COUNT(DISTINCT f.id) feedback_count "
        "FROM programs p LEFT JOIN courses c ON c.program=p.code "
        "LEFT JOIN students s ON s.program=p.code "
        "LEFT JOIN feedback f ON f.course_code=c.code GROUP BY p.code ORDER BY p.code"
    ))
    ca = c.execute(
        "SELECT ROUND(AVG(teaching),2) teaching,ROUND(AVG(knowledge),2) knowledge,"
        "ROUND(AVG(communication),2) communication,ROUND(AVG(punctuality),2) punctuality,"
        "ROUND(AVG(interaction),2) interaction FROM feedback"
    ).fetchone()
    c.close()
    return ok({"counts":counts,"faculty_rankings":rankings,
               "program_stats":prog_stats,"criteria_avgs":dict(ca) if ca else {}})

@app.route("/api/admin/report/csv")
def download_csv():
    c = get_conn()
    data = c.execute(
        "SELECT f.id,f.student_id,s.name,f.faculty_id,fac.name,f.course_code,c.name,c.program,f.sem,"
        "f.teaching,f.knowledge,f.communication,f.punctuality,f.interaction,"
        "ROUND((f.teaching+f.knowledge+f.communication+f.punctuality+f.interaction)/5.0,2),"
        "f.comment,f.created_at "
        "FROM feedback f JOIN students s ON f.student_id=s.id "
        "JOIN faculty fac ON f.faculty_id=fac.id JOIN courses c ON f.course_code=c.code "
        "ORDER BY f.created_at DESC"
    ).fetchall()
    c.close()
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["ID","Student ID","Student Name","Faculty ID","Faculty Name",
                "Course Code","Course Name","Programme","Semester",
                "Teaching","Knowledge","Communication","Punctuality","Interaction",
                "Overall","Comment","Date"])
    for r in data: w.writerow(list(r))
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition":"attachment;filename=feedback_report.csv"})

@app.route("/api/students")
def get_students():
    c = get_conn()
    r = rows(c.execute(
        "SELECT s.id,s.name,s.program,p.name prog_name,s.dept "
        "FROM students s JOIN programs p ON s.program=p.code ORDER BY s.id"
    ))
    c.close(); return ok(r)

# ── INIT & RUN ──────────────────────────────────────────────────────────
def init_db():
    import hashlib as hl
    conn = sqlite3.connect(DB_PATH)
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS programs(code TEXT PRIMARY KEY,name TEXT,sems INTEGER);
    CREATE TABLE IF NOT EXISTS students(id TEXT PRIMARY KEY,name TEXT,program TEXT,dept TEXT,password TEXT);
    CREATE TABLE IF NOT EXISTS faculty(id TEXT PRIMARY KEY,name TEXT,dept TEXT,email TEXT UNIQUE,password TEXT);
    CREATE TABLE IF NOT EXISTS courses(code TEXT PRIMARY KEY,name TEXT,program TEXT,faculty_id TEXT,sem INTEGER);
    CREATE TABLE IF NOT EXISTS feedback(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT,faculty_id TEXT,course_code TEXT,
        teaching INTEGER,knowledge INTEGER,communication INTEGER,punctuality INTEGER,interaction INTEGER,
        comment TEXT DEFAULT '',sem INTEGER,created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(student_id,course_code));
    CREATE TABLE IF NOT EXISTS admins(id TEXT PRIMARY KEY,name TEXT,password TEXT);
    """)
    def hp2(p): return hl.sha256(p.encode()).hexdigest()
    cur = conn.cursor()
    if cur.execute("SELECT COUNT(*) FROM programs").fetchone()[0] == 0:
        cur.executemany("INSERT OR IGNORE INTO programs VALUES(?,?,?)",[
            ("BCA","Bachelor of Computer Applications",6),
            ("BSCCS","B.Sc. Computer Science",6),
            ("BSCIT","B.Sc. Information Technology",6),
            ("MCA","Master of Computer Applications",4),
            ("BTECH","B.Tech Computer Science & Engineering",8),
            ("MTECH","M.Tech Computer Science",4),
        ])
        sp = hp2("pass123"); fp = hp2("fac123")
        cur.executemany("INSERT OR IGNORE INTO students VALUES(?,?,?,?,?)",[
            ("H23001","Arjun Sharma","BCA","Computer Applications",sp),
            ("H23002","Priya Nair","BCA","Computer Applications",sp),
            ("H22003","Ravi Teja","BCA","Computer Applications",sp),
            ("H22004","Sunita Yadav","BCA","Computer Applications",sp),
            ("H21005","Preethi Das","BCA","Computer Applications",sp),
            ("H22006","Rahul Mehta","BSCCS","Computer Science",sp),
            ("H23007","Kavya Reddy","BSCCS","Computer Science",sp),
            ("H23008","Sneha Joshi","BSCIT","Information Technology",sp),
            ("H22009","Aditya Pillai","BSCIT","Information Technology",sp),
            ("H23010","Vikram Rao","MCA","Computer Applications",sp),
            ("H22011","Meghna Soni","MCA","Computer Applications",sp),
            ("H20012","Anjali Singh","BTECH","CSE",sp),
            ("H20013","Rohan Kulkarni","BTECH","CSE",sp),
            ("H21014","Divya Menon","BTECH","CSE",sp),
            ("H23015","Nikhil Gupta","BTECH","CSE",sp),
            ("H23016","Deepa Krishnan","MTECH","CSE",sp),
            ("H22017","Siddharth Bose","MTECH","CSE",sp),
        ])
        cur.executemany("INSERT OR IGNORE INTO faculty VALUES(?,?,?,?,?)",[
            ("FAC001","Dr. Anita Verma","Computer Science","anita@university.edu",fp),
            ("FAC002","Prof. Suresh Kumar","Computer Science","suresh@university.edu",fp),
            ("FAC003","Dr. Meera Patel","Mathematics","meera@university.edu",fp),
            ("FAC004","Prof. Rajiv Desai","Electronics","rajiv@university.edu",fp),
            ("FAC005","Dr. Kavita Sharma","Information Technology","kavita@university.edu",fp),
            ("FAC006","Prof. Arun Mishra","Computer Applications","arun@university.edu",fp),
            ("FAC007","Dr. Preethi Iyer","Computer Science","preethi@university.edu",fp),
            ("FAC008","Prof. Sanjay Tiwari","Software Engineering","sanjay@university.edu",fp),
            ("FAC009","Dr. Latha Nair","Data Science","latha@university.edu",fp),
            ("FAC010","Prof. Harish Pandey","Networks & Security","harish@university.edu",fp),
        ])
        cur.executemany("INSERT OR IGNORE INTO courses VALUES(?,?,?,?,?)",[
            ("BCA101","Fundamentals of Computers","BCA","FAC001",1),
            ("BCA102","Mathematics for Computing","BCA","FAC003",1),
            ("BCA103","Communication Skills","BCA","FAC008",1),
            ("BCA201","Programming in C","BCA","FAC001",2),
            ("BCA202","Digital Electronics","BCA","FAC004",2),
            ("BCA203","Discrete Mathematics","BCA","FAC003",2),
            ("BCA301","Data Structures","BCA","FAC001",3),
            ("BCA302","Database Management Systems","BCA","FAC002",3),
            ("BCA303","Object Oriented Programming","BCA","FAC008",3),
            ("BCA304","Numerical Methods","BCA","FAC003",3),
            ("BCA305","Computer Organisation","BCA","FAC009",3),
            ("BCA401","Operating Systems","BCA","FAC001",4),
            ("BCA402","Computer Networks","BCA","FAC002",4),
            ("BCA403","Java Programming","BCA","FAC008",4),
            ("BCA501","Software Engineering","BCA","FAC006",5),
            ("BCA502","Web Technologies","BCA","FAC008",5),
            ("BCA503","Python Programming","BCA","FAC009",5),
            ("BCA504","Information Security","BCA","FAC009",5),
            ("BCA601","Artificial Intelligence","BCA","FAC007",6),
            ("BCA602","Mobile Application Development","BCA","FAC008",6),
            ("BCA603","Project Work","BCA","FAC001",6),
            ("BSCCS101","Programming in C","BSCCS","FAC001",1),
            ("BSCCS102","Mathematics I","BSCCS","FAC003",1),
            ("BSCCS201","Data Structures","BSCCS","FAC001",2),
            ("BSCCS202","Statistics","BSCCS","FAC003",2),
            ("BSCCS301","Operating Systems","BSCCS","FAC001",3),
            ("BSCCS302","Computer Networks","BSCCS","FAC002",3),
            ("BSCCS401","Database Systems","BSCCS","FAC001",4),
            ("BSCCS402","Discrete Mathematics","BSCCS","FAC003",4),
            ("BSCCS403","Internet Technologies","BSCCS","FAC005",4),
            ("BSCCS404","Machine Learning Basics","BSCCS","FAC009",4),
            ("BSCCS501","Software Engineering","BSCCS","FAC008",5),
            ("BSCCS502","Cloud Computing","BSCCS","FAC007",5),
            ("BSCCS601","Data Mining","BSCCS","FAC009",6),
            ("BSCCS602","Project Work","BSCCS","FAC001",6),
            ("BSCIT101","IT Fundamentals","BSCIT","FAC005",1),
            ("BSCIT102","Web Design Basics","BSCIT","FAC008",1),
            ("BSCIT201","Computer Hardware & Networking","BSCIT","FAC004",2),
            ("BSCIT202","Database Administration","BSCIT","FAC005",2),
            ("BSCIT203","Python Scripting","BSCIT","FAC009",2),
            ("BSCIT301","Linux Administration","BSCIT","FAC004",3),
            ("BSCIT302","PHP & MySQL","BSCIT","FAC008",3),
            ("BSCIT401","Cyber Security","BSCIT","FAC005",4),
            ("BSCIT501","Cloud Services","BSCIT","FAC007",5),
            ("BSCIT601","IT Project Management","BSCIT","FAC008",6),
            ("MCA101","Advanced Programming","MCA","FAC001",1),
            ("MCA102","Advanced DBMS","MCA","FAC002",1),
            ("MCA103","Computer Architecture","MCA","FAC004",1),
            ("MCA201","Software Engineering","MCA","FAC005",2),
            ("MCA202","Advanced Java","MCA","FAC006",2),
            ("MCA203","Data Warehousing & Mining","MCA","FAC008",2),
            ("MCA301","Machine Learning","MCA","FAC009",3),
            ("MCA302","Network Security","MCA","FAC010",3),
            ("MCA401","Dissertation","MCA","FAC006",4),
            ("MCA402","Cloud Architecture","MCA","FAC007",4),
            ("BT101","Engineering Mathematics I","BTECH","FAC003",1),
            ("BT102","Engineering Physics","BTECH","FAC004",1),
            ("BT103","Programming in C","BTECH","FAC001",1),
            ("BT201","Engineering Mathematics II","BTECH","FAC003",2),
            ("BT202","Digital Logic Design","BTECH","FAC004",2),
            ("BT203","Data Structures","BTECH","FAC001",2),
            ("BT301","Algorithms","BTECH","FAC001",3),
            ("BT302","Computer Organisation","BTECH","FAC004",3),
            ("BT303","OOP with Java","BTECH","FAC008",3),
            ("BT401","Operating Systems","BTECH","FAC001",4),
            ("BT402","Database Management Systems","BTECH","FAC002",4),
            ("BT403","Theory of Computation","BTECH","FAC007",4),
            ("BT501","Computer Networks","BTECH","FAC002",5),
            ("BT502","Software Engineering","BTECH","FAC008",5),
            ("BT503","Artificial Intelligence","BTECH","FAC007",5),
            ("BT601","Machine Learning","BTECH","FAC001",6),
            ("BT602","Distributed Systems","BTECH","FAC002",6),
            ("BT603","Embedded Systems","BTECH","FAC004",6),
            ("BT604","Engineering Mathematics IV","BTECH","FAC003",6),
            ("BT605","Information Security","BTECH","FAC007",6),
            ("BT701","Deep Learning","BTECH","FAC009",7),
            ("BT702","Cloud Computing","BTECH","FAC007",7),
            ("BT703","Big Data Analytics","BTECH","FAC009",7),
            ("BT801","Natural Language Processing","BTECH","FAC002",8),
            ("BT802","Blockchain Technology","BTECH","FAC007",8),
            ("BT803","Major Project","BTECH","FAC008",8),
            ("MT101","Advanced Algorithms","MTECH","FAC003",1),
            ("MT102","Research Methodology","MTECH","FAC006",1),
            ("MT103","Advanced Machine Learning","MTECH","FAC007",1),
            ("MT201","Deep Neural Networks","MTECH","FAC009",2),
            ("MT202","Distributed Computing","MTECH","FAC007",2),
            ("MT301","Thesis Phase I","MTECH","FAC006",3),
            ("MT401","Thesis Phase II","MTECH","FAC006",4),
        ])
        cur.execute("INSERT OR IGNORE INTO admins VALUES(?,?,?)",
                    ("admin","System Administrator",hp2("admin123")))
        cur.executemany(
            "INSERT OR IGNORE INTO feedback(student_id,faculty_id,course_code,"
            "teaching,knowledge,communication,punctuality,interaction,comment,sem) VALUES(?,?,?,?,?,?,?,?,?,?)",[
            ("H21005","FAC006","BCA501",4,5,4,5,4,"Excellent teaching!",5),
            ("H21005","FAC008","BCA502",3,4,3,4,3,"Good but too fast",5),
            ("H22006","FAC001","BSCCS301",5,5,5,4,5,"Best professor!",3),
            ("H22006","FAC002","BSCCS302",4,4,3,5,4,"",3),
            ("H20012","FAC009","BT701",5,5,4,5,5,"Inspiring lectures",7),
            ("H20012","FAC007","BT702",4,4,4,4,4,"",7),
            ("H23010","FAC001","MCA101",4,5,4,4,5,"Very interactive",1),
        ])
    conn.commit(); conn.close()
    print(f"[DB] Ready → {DB_PATH}")

if __name__ == "__main__":
    init_db()
    print("=" * 50)
    print("  Faculty Feedback Portal")
    print("  http://localhost:5000")
    print("=" * 50)
    app.run(debug=True, port=5000)