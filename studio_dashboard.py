import streamlit as st
import pandas as pd

st.set_page_config(page_title="Portfolio Dashboard", layout="wide")
st.title("Portfolio Dashboard")

st.markdown("### Overview of all buildings")

# upload data 
props_file = st.file_uploader("Upload Properties CSV", type=['csv'])
tenants_file = st.file_uploader("Upload Tenants CSV", type=['csv'])
bank_file = st.file_uploader("Upload Bank CSV", type=['csv'])

if props_file and tenants_file and bank_file:
    props = pd.read_csv(props_file)
    tenants = pd.read_csv(tenants_file)
    bank = pd.read_csv(bank_file)

    total_units= len(tenants)
    total_rent= tenants['monthly_rent'].sum()
    total_collected= bank[bank['amount'] > 0]['amount'].sum()
    total_expenses= bank[bank['amount'] < 0]['amount'].sum()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Units", total_units)
    c2.metric("Total Rent (MRR)", f"${total_rent:,.0f}")
    c3.metric("Collected", f"${total_collected:,.0f}")
    c4.metric("Expenses", f"${total_expenses:,.0f}")

    st.subheader("At-Risk Tenants")
    st.dataframe(tenants.sample(5))

    st.subheader("Recent Bank Activity")
    st.dataframe(bank.sort_values(by='date', ascending=False).head(10))
