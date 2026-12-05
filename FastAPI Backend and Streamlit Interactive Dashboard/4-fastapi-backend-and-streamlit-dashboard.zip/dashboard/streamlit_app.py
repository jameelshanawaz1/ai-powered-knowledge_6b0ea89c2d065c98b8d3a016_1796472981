import os
import pandas as pd
import requests
import streamlit as st

API = os.getenv("API_URL", "http://localhost:8000")
st.set_page_config(page_title="Knowledge Retention Dashboard", layout="wide")


def call(method, path, **kw):
    try:
        r = requests.request(method, API + path, timeout=60, **kw)
    except requests.RequestException as e:
        st.error(f"Cannot reach API at {API}: {e}")
        st.stop()
    if r.status_code >= 400:
        st.error(r.json().get("detail", r.text) if r.headers.get("content-type", "").startswith("application/json") else r.text)
        return None
    return r.json() if r.content else {}


st.title("Knowledge Retention and Personalized Learning")
page = st.sidebar.radio("Navigate", ["Progress", "Concepts", "Retention", "Quiz"])

if page == "Progress":
    p = call("GET", "/progress")
    if p:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Concepts", p["concepts"]); c2.metric("Reviews", p["reviews"])
        c3.metric("Quizzes taken", p["quizzes_taken"]); c4.metric("Avg quiz score", p["average_quiz_score"] or "-")
        st.subheader("At risk"); st.write(", ".join(p["at_risk"]) or "None")
        st.subheader("Due for revision today"); st.write(", ".join(p["due_today"]) or "None")
        if p["recent_attempts"]:
            st.subheader("Recent quiz attempts")
            st.dataframe(pd.DataFrame(p["recent_attempts"]), use_container_width=True)

elif page == "Concepts":
    st.subheader("Add a concept")
    with st.form("add", clear_on_submit=True):
        name = st.text_input("Name"); notes = st.text_area("Study notes (used as quiz source)")
        if st.form_submit_button("Add") and name:
            if call("POST", "/concepts", json={"name": name, "notes": notes}):
                st.success("Added")
    concepts = call("GET", "/concepts") or []
    for c in concepts:
        with st.expander(c["name"]):
            n = st.text_area("Notes", c["notes"], key=f"n{c['id']}")
            a, b, d = st.columns(3)
            if a.button("Save notes", key=f"s{c['id']}"):
                call("PATCH", f"/concepts/{c['id']}", json={"notes": n}); st.success("Saved")
            score = b.number_input("Review score", 0, 100, 70, key=f"sc{c['id']}")
            if b.button("Log review", key=f"r{c['id']}"):
                call("POST", f"/concepts/{c['id']}/reviews", json={"score": score}); st.success("Logged")
            if d.button("Delete", key=f"d{c['id']}"):
                call("DELETE", f"/concepts/{c['id']}"); st.rerun()

elif page == "Retention":
    rows = call("GET", "/retention") or []
    if rows:
        df = pd.DataFrame(rows)[["name", "risk", "retention", "forgetting_window_days", "next_revision_date", "reviews"]]
        st.dataframe(df, use_container_width=True)
        tracked = [r for r in rows if r["status"] == "tracked"]
        if tracked:
            pick = st.selectbox("Forgetting curve for", tracked, format_func=lambda r: r["name"])
            cv = call("GET", f"/retention/{pick['concept_id']}/curve")
            if cv and cv["points"]:
                st.line_chart(pd.DataFrame(cv["points"]).set_index("day")["retention"])
    else:
        st.info("Add concepts and log reviews first.")

elif page == "Quiz":
    concepts = call("GET", "/concepts") or []
    if not concepts:
        st.info("Add a concept first.")
    else:
        pick = st.selectbox("Concept", concepts, format_func=lambda c: c["name"])
        if st.button("Generate 10-question quiz"):
            with st.spinner("Generating..."):
                q = call("POST", f"/quiz/{pick['id']}")
            if q:
                st.session_state["quiz"] = q; st.session_state.pop("result", None)
        q = st.session_state.get("quiz")
        if q:
            answers = []
            for i, item in enumerate(q["questions"]):
                ch = st.radio(f"{i + 1}. {item['question']}", item["options"], index=None, key=f"q{q['quiz_id']}{i}")
                answers.append(item["options"].index(ch) if ch is not None else None)
            if st.button("Submit answers"):
                st.session_state["result"] = call("POST", f"/quiz/{q['quiz_id']}/submit", json={"answers": answers})
            res = st.session_state.get("result")
            if res:
                st.success(f"Score: {res['correct']}/{res['total']} ({res['score_percent']}%)")
                for i, r in enumerate(res["results"], 1):
                    st.write(("Correct" if r["correct"] else "Incorrect") + f" - Q{i}: {r['explanation']}")
