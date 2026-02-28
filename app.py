import streamlit as st
import sqlite3
import pandas as pd
import hashlib
import pyttsx3

st.set_page_config(page_title="Student Analytics Portal", layout="wide")

# ================= DATABASE =================
conn = sqlite3.connect("students.db", check_same_thread=False)
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS students(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    subject TEXT,
    marks INTEGER
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT,
    role TEXT
)
""")
conn.commit()

# ================= TEXT TO SPEECH =================
def speak(text):
    engine = pyttsx3.init()
    engine.say(text)
    engine.runAndWait()

# ================= HASH FUNCTION =================
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ================= USER FUNCTIONS =================
def signup_user(username, password, role):
    try:
        c.execute("INSERT INTO users(username, password, role) VALUES (?, ?, ?)",
                  (username.lower(), hash_password(password), role))
        conn.commit()
        return True
    except:
        return False

def login_user(username, password):
    c.execute("SELECT password, role FROM users WHERE username=?",
              (username.lower(),))
    data = c.fetchone()
    if data and data[0] == hash_password(password):
        return data[1]
    return None

# ================= STUDENT FUNCTIONS =================
def add_student(name, subject, marks):
    c.execute("INSERT INTO students(name, subject, marks) VALUES (?, ?, ?)",
              (name, subject, marks))
    conn.commit()

def view_students():
    c.execute("SELECT * FROM students")
    return c.fetchall()

def update_student(student_id, name, subject, marks):
    c.execute("UPDATE students SET name=?, subject=?, marks=? WHERE id=?",
              (name, subject, marks, student_id))
    conn.commit()

def delete_student(student_id):
    c.execute("DELETE FROM students WHERE id=?", (student_id,))
    conn.commit()

# ================= SESSION =================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "messages" not in st.session_state:
    st.session_state.messages = []

# ================= LOGIN PAGE =================
if not st.session_state.logged_in:

    st.title("🎓 Student Analytics Portal")

    option = st.radio("", ["Login", "Sign Up"], horizontal=True)

    if option == "Login":
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        if st.button("Login"):
            role = login_user(username, password)
            if role:
                st.session_state.logged_in = True
                st.session_state.username = username
                st.session_state.role = role
                st.rerun()
            else:
                st.error("Invalid Credentials")

    else:
        username = st.text_input("Create Username")
        password = st.text_input("Create Password", type="password")
        role = st.selectbox("Select Role", ["Admin", "Student"])

        if st.button("Sign Up"):
            if signup_user(username, password, role):
                st.success("Account Created! Please Login.")
            else:
                st.error("Username already exists!")

# ================= MAIN DASHBOARD =================
else:

    st.sidebar.title(f"👋 {st.session_state.username} ({st.session_state.role})")

    menu = ["Dashboard", "Add", "View", "Update",
            "Delete", "Analytics", "Export CSV", "Chatbot", "Logout"]

    choice = st.sidebar.selectbox("Navigation", menu)

    data = view_students()
    df = pd.DataFrame(data, columns=["ID", "Name", "Subject", "Marks"])

    st.title("🎓 Student Analytics Dashboard")

    # ================= DASHBOARD =================
    if choice == "Dashboard":
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Students", len(df))
        col2.metric("Average Marks", round(df["Marks"].mean(), 2) if not df.empty else 0)
        col3.metric("Highest Marks", df["Marks"].max() if not df.empty else 0)

    # ================= ADD =================
    elif choice == "Add":
        if st.session_state.role != "Admin":
            st.warning("⚠ Only Admin can add students.")
        else:
            name = st.text_input("Student Name")
            subject = st.selectbox("Subject", [
                "Data Analytics",
                "Open Source Development",
                "Python Programming",
                "Machine Learning"
            ])
            marks = st.slider("Marks", 0, 100)

            if st.button("Add Student"):
                add_student(name, subject, marks)
                st.success("Student Added Successfully")

    # ================= VIEW =================
    elif choice == "View":
        st.dataframe(df)

    # ================= UPDATE =================
    elif choice == "Update":
        if st.session_state.role != "Admin":
            st.warning("⚠ Only Admin can update.")
        else:
            student_id = st.number_input("Student ID", step=1)
            name = st.text_input("New Name")
            subject = st.text_input("New Subject")
            marks = st.slider("New Marks", 0, 100)

            if st.button("Update"):
                update_student(student_id, name, subject, marks)
                st.success("Updated Successfully")

    # ================= DELETE =================
    elif choice == "Delete":
        if st.session_state.role != "Admin":
            st.warning("⚠ Only Admin can delete.")
        else:
            student_id = st.number_input("Student ID", step=1)
            if st.button("Delete"):
                delete_student(student_id)
                st.success("Deleted Successfully")

    # ================= ANALYTICS =================
    elif choice == "Analytics":
        if not df.empty:
            st.bar_chart(df.set_index("Name")["Marks"])
            subject_avg = df.groupby("Subject")["Marks"].mean()
            st.subheader("Subject-wise Average")
            st.bar_chart(subject_avg)
        else:
            st.warning("No Data Available")

    # ================= EXPORT CSV =================
    elif choice == "Export CSV":
        if not df.empty:
            csv = df.to_csv(index=False).encode('utf-8')
            st.download_button("Download CSV File",
                               data=csv,
                               file_name="students_data.csv",
                               mime="text/csv")
        else:
            st.warning("No Data Available")

    # ================= CHATBOT =================
    elif choice == "Chatbot":

        st.subheader("🤖 Smart Assistant")

        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        prompt = st.chat_input("Type your question...")

        if prompt:

            st.session_state.messages.append({"role": "user", "content": prompt})

            user_input = prompt.lower()

            if "hi" in user_input:
                reply = """Hi 👋 Ask me:

• Total Students
• Average Marks
• Topper
• Show Student List
• Subject Analytics
• Available Subjects
"""

            elif "total" in user_input:
                reply = f"Total Students: {len(df)}"

            elif "average" in user_input:
                reply = f"Average Marks: {round(df['Marks'].mean(),2) if not df.empty else 0}"

            elif "topper" in user_input:
                if not df.empty:
                    topper = df.loc[df["Marks"].idxmax()]
                    reply = f"Topper is {topper['Name']} with {topper['Marks']} marks"
                else:
                    reply = "No data available."

            elif "list" in user_input:
                reply = "Here is the Student List 👇"
                st.chat_message("assistant").markdown(reply)
                st.dataframe(df)
                speak("Here is the student list")
                st.session_state.messages.append({"role": "assistant", "content": reply})
                st.stop()

            elif "analytics" in user_input:
                if not df.empty:
                    reply = "Showing Subject-wise Analytics 📊"
                    st.chat_message("assistant").markdown(reply)
                    subject_avg = df.groupby("Subject")["Marks"].mean()
                    st.bar_chart(subject_avg)
                    speak("Showing subject analytics")
                    st.session_state.messages.append({"role": "assistant", "content": reply})
                    st.stop()
                else:
                    reply = "No data available."

            elif "subjects" in user_input:
                if not df.empty:
                    subjects = df["Subject"].unique()
                    reply = "Available Subjects:\n\n"
                    for sub in subjects:
                        reply += f"- {sub}\n"
                else:
                    reply = "No subjects available."

            else:
                reply = "Ask about total, average, topper, student list, subject analytics or available subjects."

            speak(reply)

            st.session_state.messages.append({"role": "assistant", "content": reply})

            with st.chat_message("assistant"):
                st.markdown(reply)

    # ================= LOGOUT =================
    elif choice == "Logout":
        st.session_state.logged_in = False
        st.session_state.messages = []
        st.rerun()