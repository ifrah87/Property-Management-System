import streamlit as st
import pandas as pd
from datetime import date, datetime 

st.set_page_config(page_title='Rent Reconciler', layout='wide')
st.title('Monthly Rent Reconciler')

st.markdown('''
***How it works***
1. Upload **Tenants CSV** (id, name, unit, monthly_rent, due_day, reference)
2. Upload **Bank CSV***(date, description, amount, type, property_id, tenant_id)
3. Select the month → see Paid / Outstanding / Aging / Expenses
4. Download the reconciliation CSV
''')

def _norm_cols(df):
    df.columns= [c.strip().lower() for c in df.columns]
    return df

def _to_dt(s):
    return pd.to_datetime(s, errors='coerce')

def choose_month():
    return st.date_input('Month to reconcile', date.today().replace(day=1))
                         
def match_payments(bank, tenants):
    bank = bank.copy()
    bank['tenant_id'] = pd.NA

    # build {reference_lower: id}
    ref_map = (
        tenants.dropna(subset=['reference'])
               .assign(reference=lambda d: d['reference'].astype(str).str.strip().str.lower())
               .set_index('reference')['id']
               .to_dict()
    )

    def by_ref(desc):
        if pd.isna(desc): 
            return pd.NA
        d = str(desc).lower()
        for ref, tid in ref_map.items():
            if ref and ref in d:
                return tid
        return pd.NA

    bank['tenant_id'] = bank['description'].apply(by_ref)
    return bank


def due_date_for_month(due_day: int, year: int, month: int):
    return datetime(year, month, min(max(int(due_day), 1), 28))


left, right= st.columns(2)
with left:
    tenants_file= st.file_uploader('Upload Tenants CSV', type=['csv'])
with right:
    bank_file= st.file_uploader('Upload Bank CSV', type=['csv'])

sel_date= choose_month()

if tenants_file and bank_file:
    tenants=_norm_cols(pd.read_csv(tenants_file))
    bank= _norm_cols(pd.read_csv(bank_file))

    tenants['id'] = pd.to_numeric(tenants['id'], errors='coerce').astype('Int64')
    tenants['monthly_rent'] = pd.to_numeric(tenants['monthly_rent'], errors='coerce').fillna(0)
    tenants['due_day'] = pd.to_numeric(tenants['due_day'], errors='coerce').fillna(1).astype(int)
    bank['amount'] = pd.to_numeric(bank['amount'], errors='coerce')
    bank['date'] = _to_dt(bank['date'])

    year, month= sel_date.year, sel_date.month
    mstart=pd.Timestamp(year= year, month=month, day=1)
    mend= mstart + pd.offsets.MonthEnd(1)
    bank_m= bank[(bank['date'] >= mstart) & (bank['date'] < mend)]

    bank_rent = bank_m[bank_m['amount'] > 0].copy()
    bank_exp = bank_m[bank_m['amount'] < 0].copy()

    bank_rent = match_payments(bank_rent, tenants)
    paid_by_tenant = bank_rent.groupby('tenant_id')['amount'].sum()

    tenants['expected'] = tenants['monthly_rent']
    tenants['paid'] = tenants['id'].map(paid_by_tenant).fillna(0.0)
    tenants['outstanding'] = (tenants['expected'] - tenants['paid']).clip(lower=0.0)
    tenants['due_date'] = tenants['due_day'].apply(lambda d: due_date_for_month(d, year, month))
    tenants['days_past_due'] = (pd.Timestamp(date.today()) - tenants['due_date']).dt.days


    def bucket(days, bal):
        if bal <= 0 or days <= 0: return 'Current'
        if days <= 30: return '1-30'
        if days <= 60: return '31-60'
        if days <= 90: return '61-90'
        return '90+'

    tenants['aging'] = tenants.apply(lambda r: bucket(r['days_past_due'], r['outstanding']), axis=1)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric('MRR', f"${tenants['expected'].sum():,.0f}")
    c2.metric('Collected', f"${tenants['paid'].sum():,.0f}")
    c3.metric('Outstanding', f"${tenants['outstanding'].sum():,.0f}")
    c4.metric('Expenses', f"${-bank_exp['amount'].sum():,.0f}")

    st.subheader('Tenant Reconciliation')
    st.dataframe(tenants[['name','unit','expected','paid','outstanding','aging']])

    st.subheader('Expenses')
    st.dataframe(bank_exp)

    csv = tenants.to_csv(index=False).encode('utf-8')
    st.download_button("Download reconciliation CSV", csv, "reconciliation.csv", "text/csv")
