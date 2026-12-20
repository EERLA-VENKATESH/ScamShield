"""ScamShield Streamlit app: paste an SMS, WhatsApp text or URL and get an explained second opinion."""
import streamlit as st

from scamshield.model import load_or_train
from scamshield.text import TIPS, categorise, find_triggers, normalize
from scamshield.urlfeat import url_signals

st.set_page_config(page_title="ScamShield", page_icon="🛡️", layout="centered")


@st.cache_resource
def get_model():
    return load_or_train()


st.title("🛡️ ScamShield")
st.caption("Research demo. Not a bank, not a fraud control, and not a substitute for calling your bank.")

# Decision threshold. 0.515 is the value that gives 95% recall on the SMS test set.
threshold = st.sidebar.slider(
    "Decision threshold",
    min_value=0.05,
    max_value=0.95,
    value=0.515,
    step=0.01,
    help="Higher = fewer false alarms but more missed scams. Lower = catches more scams but flags more genuine messages.",
)
st.sidebar.caption("Default 0.515 = 95% recall on the SMS test set.")

text = st.text_area("Paste a message", height=140, placeholder="e.g. Your KYC expires today, update at ...")
url = st.text_input("Optional: a link from the message", placeholder="https://...")

if st.button("Check", type="primary"):
    if not text.strip() and not url.strip():
        st.warning("Paste a message or a link first.")
    else:
        if text.strip():
            if len(text) > 2000:
                st.error("Message too long. Paste the first 2,000 characters.")
                st.stop()
            model = get_model()
            prob = float(model.predict_proba([normalize(text)])[0, 1])
            flagged = prob >= threshold
            triggers = sorted(set(find_triggers(text)))
            category = categorise(triggers)

            st.subheader("Risk")
            st.progress(min(max(prob, 0.0), 1.0), text=f"Model score {prob:.2f} (higher = more scam-like)")
            if flagged:
                st.error(f"Model decision at threshold {threshold:.2f}: FLAGGED as scam-like")
            else:
                st.success(f"Model decision at threshold {threshold:.2f}: not flagged")
            if flagged and not triggers:
                st.info("Model flags this, but no known scam phrase is present. Check the sender through your bank's official channel.")

            if triggers:
                st.subheader(f"Scam category: {category}")
                st.markdown("**Phrases that triggered the check**")
                for cat, phrase in triggers:
                    st.markdown(f"- `{phrase}` ({cat})")
                st.info(TIPS.get(category, "Verify through an official channel before acting."))
            else:
                st.success("No known scam phrase found. This does not prove the message is safe.")

        if url.strip():
            st.subheader("Link check (before opening)")
            sigs = url_signals(url)
            if sigs:
                for name, weight in sigs:
                    st.markdown(f"- {name} (weight {weight})")
            else:
                st.write("No suspicious URL features found. This is not proof the link is safe.")

st.divider()
with st.expander("Limitations and model card"):
    st.markdown(
        """
- **Trained on English SMS from 2000s UK/Singapore data.** Performance drops on modern Indian bank, UPI and Hinglish messages (see `results.md`).
- **Genuine bank and OTP messages can be flagged.** On a synthetic India-style set, about half of genuine bank/OTP messages scored above the threshold.
- **Phrase rules are hand-written.** They miss new wording and can fire on innocent text.
- **Link checks use only features visible before opening the page.** They do not visit the site.
- **Synthetic test messages.** The India-style set is generated from templates. It is not real user data.
- Do not use this for real financial decisions. If in doubt, call your bank on the number printed on your card.
"""
    )