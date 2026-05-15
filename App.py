pythonimport streamlit as st
import pandas as pd
import datetime
import io

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="2026 Cash Register", page_icon="💵", layout="wide")

# --- INITIALIZE GLOBAL STATES ---
if "menu" not in st.session_state:
    st.session_state.menu = {
        "BRC Fries": 10.00,
        "Pulled Pork Nachos": 12.00,
        "Pulled Pork Sandwich": 8.00,
        "Cheese Sticks": 8.00,
        "Corn Nuggets": 8.00,
        "Cheeseburger": 7.00,
        "Hamburger": 7.00,
        "Hot Dog": 5.00,
        "Soft Pretzel": 4.00,
        "Popcorn": 3.00,
        "Candy / Candy Bars": 2.00,
        "Soda (Can)": 2.50,
        "Bottled Water": 2.00
    }

if "cart" not in st.session_state:
    st.session_state.cart = {}  # Format: {item_name: quantity}

if "sales_ledger" not in st.session_state:
    st.session_state.sales_ledger = []

if "total_revenue_per_item" not in st.session_state:
    st.session_state.total_revenue_per_item = {item: 0.0 for item in st.session_state.menu}

if "total_qty_per_item" not in st.session_state:
    st.session_state.total_qty_per_item = {item: 0 for item in st.session_state.menu}

# --- HEADER ---
st.title("💵 2026 Concession Stand Cash Register")
st.markdown("Tax-Free, Cash-Only Workflow. Adjust active quantities and track nightly cash totals.")
st.divider()

# --- LAYOUT: REGISTER INPUT & ACTIVE TRANSACTION ---
col1, col2 = st.columns([1, 1.2])

with col1:
    st.subheader("🛒 Tap to Add to Tab")
    
    # Render menu items as register keys
    for item, price in st.session_state.menu.items():
        if st.button(f"➕ Add {item} — ${price:.2f}", key=f"add_{item}", use_container_width=True):
            if item in st.session_state.cart:
                st.session_state.cart[item] += 1
            else:
                st.session_state.cart[item] = 1
            st.rerun()

with col2:
    st.subheader("📝 Current Customer Tab")
    
    if not st.session_state.cart:
        st.info("Tab is empty. Tap items on the left to start running up a charge.")
    else:
        tab_total = 0.0
        
        # Display active items with live quantity inputs and delete choices
        for item in list(st.session_state.cart.keys()):
            qty = st.session_state.cart[item]
            price = st.session_state.menu[item]
            subtotal = qty * price
            tab_total += subtotal
            
            c_name, c_qty, c_del = st.columns()
            
            with c_name:
                st.markdown(f"**{item}**  \n${price:.2f} each (Subtotal: ${subtotal:.2f})")
                
            with c_qty:
                new_qty = st.number_input(
                    "Qty", 
                    min_value=1, 
                    value=int(qty), 
                    key=f"qty_{item}"
                )
                if new_qty != qty:
                    st.session_state.cart[item] = new_qty
                    st.rerun()
                    
            with c_del:
                st.markdown("<div style='padding-top: 24px;'></div>", unsafe_allow_html=True)
                if st.button("🗑️ Delete", key=f"del_{item}", type="primary", use_container_width=True):
                    del st.session_state.cart[item]
                    st.rerun()
                    
        st.divider()
        st.markdown(f"### 🚨 Total Cash Due: **${tab_total:.2f}**")
        
        # Direct Cash Out Option
        if st.button("✅ Cash Out & Log Transaction", type="secondary", use_container_width=True):
            timestamp = datetime.datetime.now().strftime("%I:%M:%S %p")
            
            for cart_item, cart_qty in st.session_state.cart.items():
                item_price = st.session_state.menu[cart_item]
                line_total = item_price * cart_qty
                
                # Update individual total metrics immediately
                st.session_state.total_qty_per_item[cart_item] += cart_qty
                st.session_state.total_revenue_per_item[cart_item] += line_total
                
                # Store line logs
                st.session_state.sales_ledger.append({
                    "Time": timestamp,
                    "Item": cart_item,
                    "Qty Sold": cart_qty,
                    "Cash Collected": line_total
                })
                
            # Clear window grid for the next guest
            st.session_state.cart = {}
            st.toast("Cash transaction saved!")
            st.rerun()

st.divider()

# --- LOWER DASHBOARD: END OF NIGHT REPORTING ---
st.header("📊 Nightly Summary Reports")
tab1, tab2, tab3 = st.tabs(["📦 Cash Revenue By Item", "📋 Complete Audit Trail", "⚙️ Admin Controls"])

# Compile baseline data frame for use in reports and exports
summary_data = []
grand_total_revenue = 0.0

for item in st.session_state.menu:
    qty_sold = st.session_state.total_qty_per_item[item]
    rev_made = st.session_state.total_revenue_per_item[item]
    grand_total_revenue += rev_made
    
    summary_data.append({
        "Menu Item": item,
        "Total Amount Ran Up (Qty)": qty_sold,
        "Total Cash Made": rev_made
    })
df_summary = pd.DataFrame(summary_data)

with tab1:
    # Format copy for user-facing visual clean look
    df_visual = df_summary.copy()
    df_visual["Total Cash Made"] = df_visual["Total Cash Made"].map("${:,.2f}".format)
    st.dataframe(df_visual, use_container_width=True, hide_index=True)
    
    st.metric(label="💰 Grand Total Cash in Drawer", value=f"${grand_total_revenue:.2f}")

with tab2:
    if st.session_state.sales_ledger:
        df_ledger = pd.DataFrame(st.session_state.sales_ledger)
        st.dataframe(df_ledger, use_container_width=True, hide_index=True)
    else:
        st.info("No cash transactions logged yet.")

with tab3:
    st.subheader("📥 Export Nightly Data")
    st.markdown("Download a spreadsheet file containing your item sales summary and complete transaction log.")
    
    # Create excel buffer in memory to allow downloading without system path configurations
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        df_summary.to_excel(writer, sheet_name='Item Summary', index=False)
        if st.session_state.sales_ledger:
            pd.DataFrame(st.session_state.sales_ledger).to_excel(writer, sheet_name='Audit Trail', index=False)
    
    st.download_button(
        label="📥 Download Summary Report (.xlsx)",
        data=buffer.getvalue(),
        file_name=f"concession_report_{datetime.date.today().strftime('%Y_%m_%d')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True
    )
    
    st.divider()
    st.subheader("⚠️ Reset Register Data")
    st.markdown("Clicking this button will erase the active register session, resetting all item counts and financial ledger logs back to zero for the next night.")
    
    if st.button("🗑️ Reset All Shift Totals to $0.00", type="primary", use_container_width=True):
        st.session_state.cart = {}
        st.session_state.sales_ledger = []
        st.session_state.total_revenue_per_item = {item: 0.0 for item in st.session_state.menu}
        st.session_state.total_qty_per_item = {item: 0 for item in st.session_state.menu}
        st.success("All totals have been wiped clean. Ready for the next shift!")
        st.rerun()
