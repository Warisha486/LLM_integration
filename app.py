import httpx
import streamlit as st

st.set_page_config(
    page_title="AI Scam & Fraud Checker",
    page_icon="🛡️",
    layout="centered",
)

EXAMPLE_MESSAGES = {
    "Bank OTP Scam": (
        "Apka bank account block hone wala hai! Foran apna ATM PIN aur 6-digit OTP "
        "is number par bhejen warna account band kar diya jayega."
    ),
    "Prize / Lottery Scam": (
        "Mubarak ho! Aap ne Jeeto Pakistan mein 10 Lakh rupay jeet liye hain. "
        "Inam hasil karne ke liye pehle 5000 processing fee JazzCash par send karen."
    ),
    "Safe Message": (
        "Assalam-o-Alaikum, aaj shaam 6 baje chai par milte hain. "
        "Main location WhatsApp kar doonga."
    ),
}

if "message_input" not in st.session_state:
    st.session_state["message_input"] = ""
if "history" not in st.session_state:
    st.session_state["history"] = []
if "last_result" not in st.session_state:
    st.session_state["last_result"] = None


def set_example(text: str) -> None:
    st.session_state["message_input"] = text


def clear_form() -> None:
    st.session_state["message_input"] = ""
    st.session_state["last_result"] = None


def detect_status(analysis: str) -> tuple[str, str]:
    """Infer risk badge level and label from the LLM Roman Urdu response."""
    lower = analysis.lower()
    if "high risk" in lower:
        return "error", "High Risk Scam"
    if "suspicious" in lower:
        return "warning", "Suspicious"
    if "safe" in lower:
        return "success", "Safe"
    return "info", "Analysis Complete"


with st.sidebar:
    st.header("Settings")
    api_url = st.text_input(
        "FastAPI Backend URL",
        value="http://127.0.0.1:8000",
        help="URL where your main.py FastAPI server is running.",
    ).rstrip("/")

    st.divider()
    st.subheader("Try Example Messages")
    for label, sample in EXAMPLE_MESSAGES.items():
        st.button(
            label,
            key=f"example_{label}",
            on_click=set_example,
            args=(sample,),
            use_container_width=True,
        )

    st.divider()
    st.caption(
        "Make sure the FastAPI backend is running first:\n\n"
        "`uvicorn main:app --reload`"
    )

st.title("🛡️ AI Scam & Fraud Checker")
st.caption(
    "Paste any SMS, WhatsApp, or email message below to check if it looks like a scam. "
    "Results are returned in simple Roman Urdu."
)

message = st.text_area(
    "Message to check",
    key="message_input",
    height=150,
    placeholder="Yahan suspicious message paste karen...",
)

col1, col2 = st.columns([1, 1])
with col1:
    check_clicked = st.button("Check Message", type="primary", use_container_width=True)
with col2:
    st.button("Clear", on_click=clear_form, use_container_width=True)

if check_clicked:
    cleaned = message.strip()
    if not cleaned:
        st.warning("Please enter or paste a message before checking.")
    else:
        with st.spinner("Analyzing message..."):
            try:
                response = httpx.post(
                    f"{api_url}/check-scam",
                    json={"message": cleaned},
                    timeout=30.0,
                )
                response.raise_for_status()
                analysis = response.json().get("analysis", "")
                level, badge_label = detect_status(analysis)

                result_entry = {
                    "message": cleaned,
                    "analysis": analysis,
                    "level": level,
                    "label": badge_label,
                }
                st.session_state["last_result"] = result_entry
                st.session_state["history"].insert(0, result_entry)

            except httpx.ConnectError:
                st.error(
                    f"Could not connect to the backend at `{api_url}`. "
                    "Start FastAPI first with `uvicorn main:app --reload`."
                )
            except httpx.TimeoutException:
                st.error("Request timed out while waiting for the LLM response. Please try again.")
            except httpx.HTTPStatusError as exc:
                detail = ""
                try:
                    detail = exc.response.json().get("detail", "")
                except Exception:
                    detail = exc.response.text
                st.error(f"Backend returned an error ({exc.response.status_code}): {detail}")
            except Exception as exc:
                st.error(f"Unexpected error: {exc}")

if st.session_state["last_result"]:
    res = st.session_state["last_result"]
    st.subheader("Result")
    level = res["level"]
    label = res["label"]
    if level == "error":
        st.error(f"Status: {label}")
    elif level == "warning":
        st.warning(f"Status: {label}")
    elif level == "success":
        st.success(f"Status: {label}")
    else:
        st.info(f"Status: {label}")

    with st.container(border=True):
        st.markdown(res["analysis"])

if len(st.session_state["history"]) > 1:
    with st.expander(f"Recent Checks ({len(st.session_state['history'])})"):
        for idx, item in enumerate(st.session_state["history"], start=1):
            preview = item["message"][:80] + ("..." if len(item["message"]) > 80 else "")
            st.markdown(f"**{idx}. [{item['label']}]** {preview}")
            st.caption(item["analysis"])
            if idx < len(st.session_state["history"]):
                st.divider()
