# frontend/app.py
import os
import streamlit as st
import requests
from datetime import datetime
import pandas as pd
from pathlib import Path

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"

@st.cache_data
def load_reference_data():
    users = pd.read_csv(DATA_DIR / "users_data.csv")
    cards = pd.read_csv(DATA_DIR / "cards_data.csv")
    return users, cards

def main():
    st.set_page_config(page_title="Fraud Intelligence", layout="centered")
    st.title("Fraud Intelligence")

    st.write("Submit a transaction and view the decision in real time.")

    users, cards = load_reference_data()

    with st.form("tx_form"):
        col1, col2 = st.columns(2)

        with col1:
            client_id = st.selectbox(
                "Client ID",
                options=sorted(users["id"].unique()),
            )
            card_candidates = cards[cards["client_id"] == client_id]
            if card_candidates.empty:
                card_id = st.selectbox("Card ID", options=sorted(cards["id"].unique()))
            else:
                card_id = st.selectbox(
                    "Card ID",
                    options=sorted(card_candidates["id"].unique()),
                )

            amount = st.number_input(
                "Amount",
                min_value=0.0,
                step=1.0,
                value=100.0,
            )
            currency = st.text_input("Currency", value="USD")

        with col2:
            merchant_country = st.text_input("Merchant Country (ISO2)", value="US")
            mcc = st.text_input("MCC (Merchant Category Code)", value="5812")
            entry_mode = st.selectbox(
                "Entry Mode",
                options=["ECOM", "CHIP", "MAGSTRIPE", "CONTACTLESS", "MANUAL"],
            )
            channel_type = st.selectbox(
                "Channel Type",
                options=["POS", "ONLINE", "ATM"],
            )

        default_time = datetime.utcnow().isoformat(timespec="seconds") + "Z"
        event_time = st.text_input(
            "Event Time (ISO 8601)",
            value=default_time,
        )

        submitted = st.form_submit_button("Submit transaction")

    if submitted:
        payload = {
            "transaction_id": None,
            "event_time": event_time,
            "amount": amount,
            "currency": currency,
            "client_id": int(client_id),
            "card_id": int(card_id),
            "merchant_country": merchant_country.upper() or None,
            "mcc": mcc or None,
            "entry_mode": entry_mode,
            "channel_type": channel_type,
        }

        try:
            with st.spinner("Calling backend API"):
                resp = requests.post(
                    f"{BACKEND_URL}/v1/transactions/score",
                    json=payload,
                    timeout=10,
                )

            if resp.status_code != 200:
                st.error(f"Backend error {resp.status_code}: {resp.text}")
                return

            data = resp.json()
            decision = data["decision"]
            prob = data["probability_fraud"]
            reasons = data["reasons"]

            if decision == "REJECT":
                st.error(f"Decision: {decision}  |  Fraud probability: {prob:.2f}")
            elif decision == "PEND":
                st.warning(f"Decision: {decision}  |  Fraud probability: {prob:.2f}")
            else:
                st.success(f"Decision: {decision}  |  Fraud probability: {prob:.2f}")

            st.subheader("Reasoning")
            for r in reasons:
                st.markdown(f"- {r}")

            with st.expander("Raw features sent to model"):
                st.json(data["raw_features"])

        except Exception as e:
            st.exception(e)

if __name__ == "__main__":
    main()
