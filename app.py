from pathlib import Path
from datetime import date, datetime, timedelta
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Engineering Degree OS", page_icon="🎓", layout="wide")
ROOT = Path(__file__).parent
DATA = ROOT / "data"

FILES = {
    "semesters": "semesters.csv",
    "courses": "courses.csv",
    "calendar": "academic_calendar.csv",
    "assessments": "assessments.csv",
    "scores": "scores.csv",
    "plan": "plan_checklist.csv",
}

def load_data(key):
    path = DATA / FILES[key]
    try:
        return pd.read_csv(path)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        st.warning(f"{FILES[key]} is missing or empty. Add the required columns in Data Admin.")
        return pd.DataFrame()

def save_data(key, df):
    DATA.mkdir(exist_ok=True)
    df.to_csv(DATA / FILES[key], index=False)

def safe_date(value):
    try:
        return pd.to_datetime(value).date()
    except Exception:
        return None

semesters = load_data("semesters")
courses = load_data("courses")
calendar = load_data("calendar")
assessments = load_data("assessments")
scores = load_data("scores")
plan = load_data("plan")

# Light, responsive styling
st.markdown("""
<style>
.stApp {background: #f5f7fb;}
.block-container {padding-top: 1.5rem; max-width: 1450px;}
[data-testid="stSidebar"] {background: #101b33;}
[data-testid="stSidebar"] * {color: #f4f7ff !important;}
.hero {padding: 1.35rem 1.6rem; border-radius: 18px; color: white;
background: linear-gradient(115deg,#101b33,#244b78); margin-bottom: 1rem;}
.hero h1 {margin:0; font-size:2rem;}
.hero p {color:#dce8f8; margin:.35rem 0 0 0;}
div[data-testid="stMetric"] {background:white; padding:14px 16px; border:1px solid #e7ebf2; border-radius:14px;}
div[data-testid="stTabs"] button {font-weight:600;}
</style>
""", unsafe_allow_html=True)

st.sidebar.markdown("## 🎓 Degree OS")
st.sidebar.caption("Your engineering command center")
page = st.sidebar.radio("NAVIGATION", [
    "Dashboard", "Semesters 1–8", "Courses & Syllabus", "University Syllabus",
    "Academic Calendar", "Internal Assessments", "Status Tracker",
    "Scorecard", "Plan & Checklist", "Ask Degree AI", "Data Admin"
])
st.sidebar.divider()
st.sidebar.caption("Prototype • Update sample data with official college information")

def metric_progress():
    if semesters.empty or "total_credits" not in semesters or "completed_credits" not in semesters:
        return 0, 0, 0
    total = pd.to_numeric(semesters.total_credits, errors="coerce").fillna(0).sum()
    done = pd.to_numeric(semesters.completed_credits, errors="coerce").fillna(0).sum()
    return int(total), int(done), round((done/total)*100) if total else 0

total_credits, completed_credits, completion = metric_progress()
current_sem = 3
if not semesters.empty and "status" in semesters:
    active = semesters[semesters.status.astype(str).str.lower().eq("in progress")]
    if not active.empty:
        current_sem = int(active.iloc[0]["semester"])

today = date.today()

def upcoming_assessment():
    if assessments.empty or "date" not in assessments:
        return "No assessment loaded"
    temp = assessments.copy()
    temp["_date"] = pd.to_datetime(temp["date"], errors="coerce").dt.date
    upcoming = temp[temp["_date"].notna() & (temp["_date"] >= today)].sort_values("_date")
    if upcoming.empty: return "No upcoming assessment"
    r = upcoming.iloc[0]
    return f'{r.get("assessment_type","Assessment")} • {r["_date"]}'

def upcoming_holiday():
    if calendar.empty or not {"date","event_type"}.issubset(calendar.columns):
        return "No calendar event loaded"
    temp = calendar.copy()
    temp["_date"] = pd.to_datetime(temp["date"], errors="coerce").dt.date
    upcoming = temp[temp["_date"].notna() & (temp["_date"] >= today) & temp.event_type.astype(str).str.lower().isin(["holiday","leave"])].sort_values("_date")
    if upcoming.empty: return "No upcoming holiday loaded"
    r = upcoming.iloc[0]
    return f'{r.get("title","Holiday")} • {r["_date"]}'

if page == "Dashboard":
    st.markdown('<div class="hero"><h1>My Engineering Degree OS</h1><p>One place to plan, track and complete your 8-semester engineering journey.</p></div>', unsafe_allow_html=True)
    a,b,c,d = st.columns(4)
    a.metric("Current semester", f"Semester {current_sem}")
    b.metric("Degree completion", f"{completion}%")
    c.metric("Credits completed", f"{completed_credits} / {total_credits}")
    d.metric("Courses tracked", len(courses) if not courses.empty else 0)
    st.subheader("Your next milestones")
    x,y = st.columns(2)
    x.info("📘 **Next assessment**\n\n" + upcoming_assessment())
    y.info("🌿 **Next holiday / leave**\n\n" + upcoming_holiday())
    st.subheader("Semester progress")
    if not semesters.empty:
        view = semesters.copy()
        view["progress"] = (pd.to_numeric(view.completed_credits,errors="coerce").fillna(0) /
                            pd.to_numeric(view.total_credits,errors="coerce").replace(0,pd.NA)).fillna(0)
        st.bar_chart(view.set_index("semester")["progress"], y_label="Completion (0–1)")
        st.dataframe(semesters, use_container_width=True, hide_index=True)
    if not scores.empty:
        pct = pd.to_numeric(scores.score,errors="coerce").sum() / max(pd.to_numeric(scores.max_marks,errors="coerce").sum(),1) * 100
        st.metric("Prototype score percentage (sample scores)", f"{pct:.1f}%")
        st.caption("This is a simple sample-data percentage, not an official university CGPA.")

elif page == "Semesters 1–8":
    st.title("Semesters 1–8")
    if not semesters.empty:
        cols = st.columns(4)
        for i, (_, r) in enumerate(semesters.sort_values("semester").iterrows()):
            with cols[i % 4]:
                st.markdown(f"### Semester {int(r['semester'])}")
                st.write(str(r.get("status","Not Started")))
                done = float(r.get("completed_credits",0) or 0)
                total = max(float(r.get("total_credits",0) or 0),1)
                st.progress(min(done/total,1.0))
                st.caption(f"{done:g} / {total:g} credits")
    else: st.info("Add semester records in Data Admin.")

elif page == "Courses & Syllabus":
    st.title("Courses & Syllabus")
    if not courses.empty:
        sem = st.selectbox("Choose semester", sorted(courses.semester.dropna().astype(int).unique()))
        filtered = courses[pd.to_numeric(courses.semester,errors="coerce")==sem]
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        st.subheader("Course details")
        if not filtered.empty:
            code = st.selectbox("Select course", filtered.course_code.astype(str).tolist())
            r = filtered[filtered.course_code.astype(str)==code].iloc[0]
            st.markdown(f"### {r.course_name}")
            st.write(f"**Credits:** {r.credits}  |  **Status:** {r.status}")
            st.write("**Topics:** " + str(r.syllabus))
    else: st.info("Add courses in Data Admin.")

elif page == "University Syllabus":
    st.title("University / Programme Syllabus")
    st.info("This section is a reference summary. Replace the sample description with your official university and college syllabus.")
    st.markdown("""
    - **Programme:** Bachelor of Engineering – Computer Science and Engineering (editable prototype)
    - **Duration:** 8 semesters
    - **Course-level detail:** See Courses & Syllabus
    - **Expected credits:** Enter the verified value from your official scheme
    """)
    st.text_input("Official syllabus source / reference", placeholder="Paste official university syllabus URL or document reference")
    st.warning("No official university regulation or CGPA formula is assumed by this prototype.")

elif page == "Academic Calendar":
    st.title("Academic / Leave Calendar")
    if not calendar.empty:
        years = ["All"] + sorted(calendar.academic_year.dropna().astype(str).unique().tolist())
        year = st.selectbox("Academic year", years)
        sems = ["All"] + sorted(calendar.semester.dropna().astype(str).unique().tolist())
        sem = st.selectbox("Semester", sems)
        v = calendar.copy()
        if year != "All": v = v[v.academic_year.astype(str)==year]
        if sem != "All": v = v[v.semester.astype(str)==sem]
        st.dataframe(v.sort_values("date"), use_container_width=True, hide_index=True)
    else: st.info("No calendar entries yet. Add them in Data Admin.")

elif page == "Internal Assessments":
    st.title("Internal Assessments & Exams")
    if not assessments.empty:
        v=assessments.copy()
        v["date"]=pd.to_datetime(v.date,errors="coerce")
        st.dataframe(v.sort_values("date"),use_container_width=True,hide_index=True)
    else: st.info("Add IA, lab, assignment and exam records in Data Admin.")

elif page == "Status Tracker":
    st.title("Course Status Tracker")
    if not courses.empty:
        sem = st.selectbox("Semester", sorted(courses.semester.dropna().astype(int).unique()))
        v=courses[pd.to_numeric(courses.semester,errors="coerce")==sem]
        counts=v.status.value_counts()
        a,b,c=st.columns(3)
        a.metric("Not Started",int(counts.get("Not Started",0)))
        b.metric("In Progress",int(counts.get("In Progress",0)))
        c.metric("Completed",int(counts.get("Completed",0)))
        done=int(counts.get("Completed",0))
        st.progress(done/max(len(v),1))
        st.dataframe(v[["course_code","course_name","credits","status"]],use_container_width=True,hide_index=True)
    else: st.info("Add courses in Data Admin.")

elif page == "Scorecard":
    st.title("Scorecard")
    if not scores.empty:
        v=scores.copy()
        v["score"]=pd.to_numeric(v.score,errors="coerce").fillna(0)
        v["max_marks"]=pd.to_numeric(v.max_marks,errors="coerce").fillna(0)
        sems=sorted(v.semester.dropna().astype(int).unique())
        for s in sems:
            part=v[pd.to_numeric(v.semester,errors="coerce")==s]
            maximum=part.max_marks.sum()
            pct=part.score.sum()/maximum*100 if maximum else 0
            st.metric(f"Semester {s} prototype score percentage",f"{pct:.1f}%")
        st.dataframe(v,use_container_width=True,hide_index=True)
        st.caption("Prototype score percentage = total score ÷ total maximum marks × 100. This is not an official CGPA.")
    else: st.info("Add marks in Data Admin.")

elif page == "Plan & Checklist":
    st.title("Plan & Checklist")
    st.write("Track semester preparation, assessments, labs, projects, documents, skills and placement readiness.")
    if not plan.empty:
        edited=st.data_editor(plan,use_container_width=True,hide_index=True,num_rows="dynamic",
            column_config={"status":st.column_config.SelectboxColumn("Status",options=["Not Started","In Progress","Done"])})
        if st.button("Save checklist",type="primary"):
            save_data("plan",edited); st.success("Checklist saved."); st.rerun()
        done=int(edited.status.astype(str).eq("Done").sum())
        st.progress(done/max(len(edited),1))
        st.caption(f"{done} of {len(edited)} tasks completed.")
    else: st.info("Add checklist items in Data Admin.")

elif page == "Ask Degree AI":
    st.title("Ask Degree AI")
    st.caption("Answers are grounded in the CSV data currently loaded by this app.")
    question=st.text_input("Ask a question",placeholder="Which courses are incomplete in Semester 3?")
    if st.button("Ask",type="primary") and question.strip():
        q=question.lower()
        answer=None
        if "incomplete" in q or "left" in q or "pending" in q:
            import re
            m=re.search(r"semester\s*(\d+)",q)
            s=int(m.group(1)) if m else current_sem
            if not courses.empty:
                v=courses[(pd.to_numeric(courses.semester,errors="coerce")==s) & (~courses.status.astype(str).str.lower().eq("completed"))]
                answer=f"Semester {s} incomplete courses: " + (", ".join(v.course_name.astype(str)) if not v.empty else "None found in the loaded data.")
        elif "assessment" in q or "ia" in q:
            answer="Next assessment: "+upcoming_assessment()
        elif "holiday" in q or "leave" in q:
            answer="Next holiday / leave: "+upcoming_holiday()
        elif "topic" in q or "syllabus" in q:
            if not courses.empty:
                matches=courses[courses.course_name.astype(str).str.lower().apply(lambda n: any(w in n for w in q.split() if len(w)>3))]
                answer="\n".join(f"{r.course_name}: {r.syllabus}" for _,r in matches.iterrows()) if not matches.empty else None
        elif "status" in q and "semester" in q:
            import re
            m=re.search(r"semester\s*(\d+)",q); s=int(m.group(1)) if m else current_sem
            r=semesters[pd.to_numeric(semesters.semester,errors="coerce")==s] if not semesters.empty else pd.DataFrame()
            if not r.empty: answer=f"Semester {s} status: {r.iloc[0].status}"
        elif "cgpa" in q or "official" in q or "regulation" in q or "eligibility" in q:
            answer="I cannot verify that from the current Degree OS data. Please check your official university regulations."
        if answer:
            st.success(answer)
            st.caption("Source: loaded degree CSV data / safe fallback")
        else:
            st.info("I cannot verify that from the current Degree OS data. Add the relevant official information to the CSV files first.")
    st.caption("Gemini API is optional. This version includes a local, data-grounded Q&A fallback and does not invent university rules.")

elif page == "Data Admin":
    st.title("Data Admin")
    st.write("Edit the tables below and save changes to the corresponding CSV file.")
    for key,label in [("semesters","Semesters"),("courses","Courses"),("calendar","Academic Calendar"),("assessments","Assessments"),("scores","Scores"),("plan","Plan & Checklist")]:
        with st.expander(label,expanded=(key=="courses")):
            df=load_data(key)
            if not df.empty:
                edited=st.data_editor(df,use_container_width=True,hide_index=True,num_rows="dynamic",key=f"edit_{key}")
                if st.button(f"Save {label}",key=f"save_{key}"):
                    save_data(key,edited); st.success(f"{label} saved."); st.rerun()
            else:
                st.caption("This CSV is empty or missing. Create it with the required columns, then refresh.")

st.sidebar.divider()
st.sidebar.caption("Built with Python + Streamlit + Pandas")
