import streamlit as st
import os
import base64
import hashlib
from datetime import datetime

# --- Design set kar rahe ---
st.set_page_config(page_title="SecureChat", page_icon="🔐", layout="wide")
st.markdown(
    """<style>.stApp{background-color:#0e1117;color:#e0e0e0} h1{color:#00e676}.stChatMessage{background-color:#1e1e1e;border:1px solid #333;border-radius:12px}.stChatMessage[data-testid="chat-message-user"]{background-color:#1b2e21;border-left:4px solid #00e676}div.stButton>button{background-color:#2e7d32;color:white;border:none;width:100%}.auth-box{background:#1e1e1e;padding:20px;border-radius:15px;border:1px solid #333}</style>""", unsafe_allow_html=True)

# --- Files aur Folders ---
USER_DB, CHAT_DIR = "users_db.txt", "chats"
if not os.path.exists(CHAT_DIR):
    os.makedirs(CHAT_DIR)  # Chat folder banao

# Password secure banao


def hash_pass(p): return hashlib.sha256(str.encode(p)).hexdigest()
def get_file(room): return os.path.join(CHAT_DIR, f"chat_{room}.txt")
def get_time(): return datetime.now().strftime("%I:%M %p")

# Login/Signup sambhalo


def manage_user(mode, u, p):
    if not os.path.exists(USER_DB):
        open(USER_DB, "w").close()  # DB file banao
    with open(USER_DB, "r+") as f:
        users = [line.split(",")[0] for line in f.readlines()]
        if mode == "create":
            if u in users:
                return False  # User pehle se hai
            f.write(f"{u},{hash_pass(p)}\n")
            return True
        elif mode == "login":
            with open(USER_DB, "r") as f:
                for line in f:
                    parts = line.strip().split(",")
                    if len(parts) >= 2:
                        usr, pwd = parts[0], parts[1]
                        if usr == u and pwd == hash_pass(p):
                            return True  # Password sahi hai
    return False

# Message file me likho


def save_msg(room, user, msg, type="TEXT", fname=""):
    with open(get_file(room), "a", encoding='utf-8') as f:
        f.write(f"{get_time()}|{user}|{type}|{msg}|{fname}\n")

# Chat history padho


def load_msgs(room):
    path = get_file(room)
    return open(path, "r", encoding='utf-8').readlines() if os.path.exists(path) else []

# Kaun online hai


def get_active_members(room):
    msgs = load_msgs(room)
    members = set()
    for m in msgs:
        try:
            members.add(m.split("|")[1])
        except:
            pass
    return list(members)

# File convert karo


def file_to_b64(f): return base64.b64encode(
    f.getvalue()).decode() if f else None


# --- Session Variables ---
for k in ['logged_in', 'username', 'room', 'ukey']:
    if k not in st.session_state:
        st.session_state[k] = False if k == 'logged_in' else 0 if k == 'ukey' else ""

# --- Chat Box UI ---


@st.fragment(run_every=1)  # Har second refresh
def chat_window(room, user):
    msgs = load_msgs(room)
    with st.container(height=450):
        if not msgs:
            st.info("Start chatting!")  # Nayi chat hai
        for m in msgs:
            try:
                parts = m.strip().split("|")
                if len(parts) < 4:
                    continue
                ts, s, typ, con = parts[:4]
                fn = parts[4] if len(parts) > 4 else ""

                if typ == "SYS":  # System message
                    st.caption(f"🔔 {con} {ts}")
                    continue

                # Message dikhao
                with st.chat_message("user" if s == user else "assistant"):
                    st.markdown(f"**{s}** <small>{ts}</small>",
                                unsafe_allow_html=True)
                    if typ == "IMG":
                        st.image(base64.b64decode(con), width=250)
                    elif typ == "VID":
                        st.video(base64.b64decode(con))
                    elif typ == "PDF":
                        st.download_button(
                            f"⬇ {fn}", base64.b64decode(con), fn)
                    else:
                        st.write(con)
            except:
                continue


# --- Main Logic Start ---
if not st.session_state.logged_in:
    c1, c2, c3 = st.columns([1, 1.5, 1])
    with c2:
        st.title("🔐 SecureChat")
        tab1, tab2 = st.tabs(["Login", "Sign Up"])

        # Login Wala Form
        with tab1:
            u, p = st.text_input("User", key="1"), st.text_input(
                "Pass", type="password", key="2")

            if st.button("Login"):
                if manage_user("login", u, p):
                    st.session_state.username = u
                    st.session_state.logged_in = True
                    st.rerun()  # Refresh karo
                else:
                    st.error("❌ Galat password hai")

        # Signup Wala Form
        with tab2:
            u2, p2 = st.text_input("New User", key="3"), st.text_input(
                "New Pass", type="password", key="4")
            if st.button("Sign Up"):
                if manage_user("create", u2, p2):
                    st.success("Account ban gaya!")
                else:
                    st.error("User pehle se hai!")

# Room Selection
elif not st.session_state.room:
    c1, c2, c3 = st.columns([1, 1.5, 1])
    with c2:
        st.markdown(f"### 👋 Hi, {st.session_state.username}")
        r = st.text_input("Enter Room Code")
        if st.button("Join Room") and r:
            st.session_state.room = r
            save_msg(
                r, "SYSTEM", f"{st.session_state.username} joined.", "SYS")
            st.rerun()
        if st.button("Logout"):
            st.session_state.logged_in = False
            st.rerun()

# Main Chat Screen
else:
    with st.sidebar:  # Side wala menu
        st.success(f"👤 {st.session_state.username}")
        st.info(f"🏠 {st.session_state.room}")
        st.divider()
        st.write("👥 **Members in Room:**")

        # Members list nikalo
        members = get_active_members(st.session_state.room)
        if members:
            for member in members:
                st.markdown(f"- 🟢 {member}")
        else:
            st.caption("Koi nahi hai abhi")

        st.divider()
        if st.button("Exit Room"):
            st.session_state.room = ""
            st.rerun()
        if st.button("Logout"):  # Bahar niklo
            st.session_state.logged_in = False
            st.session_state.room = ""
            st.rerun()

    st.header(f"📍 Room: {st.session_state.room}")
    chat_window(st.session_state.room, st.session_state.username)

    # File upload section
    c1, c2 = st.columns([9, 1])
    with c2:
        uf = st.file_uploader("📎", type=["png", "jpg", "mp4", "pdf"],
                              key=f"u_{st.session_state.ukey}", label_visibility="collapsed")
    msg = st.chat_input("Message...")

    # Data handle karo
    if uf:
        b64, typ = file_to_b64(
            uf), "IMG" if "image" in uf.type else "VID" if "video" in uf.type else "PDF"
        save_msg(st.session_state.room,
                 st.session_state.username, b64, typ, uf.name)
        st.session_state.ukey += 1
        st.rerun()
    elif msg:
        save_msg(st.session_state.room, st.session_state.username, msg, "TEXT")
        st.rerun()
