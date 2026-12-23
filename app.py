import streamlit as st
import mysql.connector
from datetime import datetime, date, time
import uuid

st.set_page_config(
    page_title="CricPass | Stadium Ticket Booking",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- DATABASE CONNECTION & HELPERS ---
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=""YOUR_MYSQL_PASSWORD"",  # <-- Replace with your MySQL password
        database="cricket_booking"
    )

def release_expired_holds():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE match_seats
        SET status = 'AVAILABLE', held_by_user_id = NULL, held_until = NULL
        WHERE match_seat_id > 0 AND status = 'HELD' AND held_until < NOW()
    """)
    conn.commit()
    cursor.close()
    conn.close()

def reset_all_seats(match_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE match_seats
        SET status = 'AVAILABLE', held_by_user_id = NULL, held_until = NULL, version = 0
        WHERE match_seat_id > 0 AND match_id = %s
    """, (match_id,))
    conn.commit()
    cursor.close()
    conn.close()

def hold_seat(match_id, seat_id, user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE match_seats
        SET status = 'HELD',
            held_by_user_id = %s,
            held_until = DATE_ADD(NOW(), INTERVAL 5 MINUTE),
            version = version + 1
        WHERE match_id = %s AND seat_id = %s
          AND (status = 'AVAILABLE' OR (status = 'HELD' AND held_until < NOW()))
    """, (user_id, match_id, seat_id))
    conn.commit()
    success = cursor.rowcount == 1
    cursor.close()
    conn.close()
    return success

def release_single_seat(match_id, seat_id, user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE match_seats
        SET status = 'AVAILABLE', held_by_user_id = NULL, held_until = NULL
        WHERE match_id = %s AND seat_id = %s AND held_by_user_id = %s AND status = 'HELD'
    """, (match_id, seat_id, user_id))
    conn.commit()
    cursor.close()
    conn.close()

def confirm_booking(match_id, user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE match_seats
        SET status = 'BOOKED', held_until = NULL, version = version + 1
        WHERE match_id = %s AND status = 'HELD'
          AND held_by_user_id = %s AND held_until >= NOW()
    """, (match_id, user_id))
    conn.commit()
    booked_count = cursor.rowcount
    cursor.close()
    conn.close()
    return booked_count

# --- ADMIN FUNCTIONS ---
def create_new_match(title, venue, match_dt):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO matches (match_title, venue, match_datetime) VALUES (%s, %s, %s)",
        (title, venue, match_dt)
    )
    new_match_id = cursor.lastrowid
    cursor.execute("""
        INSERT INTO match_seats (match_id, seat_id, status)
        SELECT %s, seat_id, 'AVAILABLE' FROM seats
    """, (new_match_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return new_match_id

def create_new_user(full_name, email):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO users (full_name, email) VALUES (%s, %s)", (full_name, email))
    conn.commit()
    cursor.close()
    conn.close()

def update_stand_price(stand_id, new_price):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE stands SET price = %s WHERE stand_id = %s", (new_price, stand_id))
    conn.commit()
    cursor.close()
    conn.close()

# --- LOAD BASE DATA ---
release_expired_holds()

conn = get_connection()
cursor = conn.cursor(dictionary=True)

cursor.execute("SELECT * FROM users")
users = cursor.fetchall()
user_map = {f"{u['full_name']}": u for u in users}

cursor.execute("SELECT * FROM matches ORDER BY match_datetime ASC")
matches = cursor.fetchall()
match_map = {f"{m['match_title']} ({m['match_datetime'].strftime('%d %b')})": m for m in matches}

cursor.execute("SELECT * FROM stands ORDER BY stand_id")
all_stands = cursor.fetchall()

# --- SIDEBAR CONTROLS ---
with st.sidebar:
    st.header("🎟️ CricPass")
    selected_match_label = st.selectbox("Select Match", list(match_map.keys()))
    match = match_map[selected_match_label]

    selected_name = st.selectbox("Active Fan Account", list(user_map.keys()))
    current_user = user_map[selected_name]
    current_user_id = current_user['user_id']
    st.caption(f"Email: {current_user['email']}")

    st.divider()
    st.subheader("Seat Legend")
    st.write("🟢 **Available** — Click to hold")
    st.write("🟡 **Your Hold** — Click to unselect")
    st.write("🟠 **Locked** — Held by another fan")
    st.write("🔴 **Sold** — Confirmed booking")

    st.divider()
    if st.button("🔄 Refresh Seats", use_container_width=True):
        st.rerun()
    if st.button("♻️ Reset Match Seats (Demo)", use_container_width=True):
        reset_all_seats(match['match_id'])
        st.rerun()

# Fetch seats for the selected match
cursor.execute("""
    SELECT ms.seat_id, s.row_label, s.seat_number, st.stand_id, st.stand_name, st.price,
           ms.status, ms.held_by_user_id, ms.held_until
    FROM match_seats ms
    JOIN seats s ON ms.seat_id = s.seat_id
    JOIN stands st ON s.stand_id = st.stand_id
    WHERE ms.match_id = %s
    ORDER BY st.stand_id, s.row_label, s.seat_number
""", (match['match_id'],))
seats = cursor.fetchall()
cursor.close()
conn.close()

# --- HEADER & FAN METRICS ---
match_dt = match['match_datetime'].strftime("%a, %d %b %Y • %I:%M %p IST")
st.title(f"🏏 {match['match_title']}")
st.caption(f"📍 {match['venue']}   |   🗓️ {match_dt}")

total_seats = len(seats)
avail_count = sum(1 for s in seats if s['status'] == 'AVAILABLE')
held_count = sum(1 for s in seats if s['status'] == 'HELD')
booked_count = sum(1 for s in seats if s['status'] == 'BOOKED')

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Capacity", f"{total_seats} Seats")
m2.metric("Available Now", f"{avail_count}")
m3.metric("In Checkout (Held)", f"{held_count}")
m4.metric("Sold Tickets", f"{booked_count}")

st.divider()

# --- MAIN NAVIGATION TABS ---
tab_booking, tab_admin = st.tabs(["🎟️ Book Tickets", "🛠️ Admin Portal"])

# ==========================================
# TAB 1: FAN TICKET BOOKING
# ==========================================
with tab_booking:
    left_col, right_col = st.columns([2, 1], gap="large")

    with left_col:
        st.info("🏟️ **GROUND & 22-YARD PITCH THIS WAY** ▲ *(All stands below face the pitch)*")

        stands = {}
        for seat in seats:
            stands.setdefault((seat['stand_name'], seat['price']), []).append(seat)

        for (stand_name, price), stand_seats in stands.items():
            stand_avail = sum(1 for s in stand_seats if s['status'] == 'AVAILABLE')
            with st.container(border=True):
                c1, c2 = st.columns([3, 1])
                c1.subheader(f"🏟️ {stand_name}")
                c2.markdown(f"### ₹{price:,.0f}")
                st.caption(f"{stand_avail} of {len(stand_seats)} seats available")

                rows = {}
                for s in stand_seats:
                    rows.setdefault(s['row_label'], []).append(s)

                for row_label, row_seats in rows.items():
                    cols = st.columns(len(row_seats))
                    for idx, seat in enumerate(row_seats):
                        label = f"{seat['row_label']}{seat['seat_number']}"
                        with cols[idx]:
                            if seat['status'] == 'AVAILABLE':
                                if st.button(f"🟢 {label}", key=f"seat_{match['match_id']}_{seat['seat_id']}", use_container_width=True):
                                    if hold_seat(match['match_id'], seat['seat_id'], current_user_id):
                                        st.rerun()
                                    else:
                                        st.toast("Seat just got taken by another fan!", icon="⏳")
                            elif seat['status'] == 'HELD':
                                if seat['held_by_user_id'] == current_user_id:
                                    if st.button(f"🟡 {label}", key=f"seat_{match['match_id']}_{seat['seat_id']}", use_container_width=True):
                                        release_single_seat(match['match_id'], seat['seat_id'], current_user_id)
                                        st.rerun()
                                else:
                                    st.button(f"🟠 {label}", key=f"seat_{match['match_id']}_{seat['seat_id']}", disabled=True, use_container_width=True)
                            else:
                                st.button(f"🔴 {label}", key=f"seat_{match['match_id']}_{seat['seat_id']}", disabled=True, use_container_width=True)

    with right_col:
        with st.container(border=True):
            st.subheader("🛒 Booking Summary")
            user_held = [s for s in seats if s['status'] == 'HELD' and s['held_by_user_id'] == current_user_id]

            if user_held:
                subtotal = float(sum(s['price'] for s in user_held))
                convenience_fee = round(subtotal * 0.05, 2)
                grand_total = subtotal + convenience_fee

                earliest_expiry = min(s['held_until'] for s in user_held if s['held_until'])
                secs_left = max(0, int((earliest_expiry - datetime.now()).total_seconds()))
                mins, secs = divmod(secs_left, 60)

                st.warning(f"⏳ Held for **{mins:02d}:{secs:02d}** — Complete payment before timer runs out")

                for s in user_held:
                    st.write(f"• **{s['stand_name']}** — Seat {s['row_label']}{s['seat_number']} (**₹{s['price']:,.0f}**)")

                st.write("---")
                st.write(f"Ticket Subtotal: **₹{subtotal:,.2f}**")
                st.write(f"Convenience Fee (5%): **₹{convenience_fee:,.2f}**")
                st.markdown(f"#### Total Payable: ₹{grand_total:,.2f}")

                if st.button("💳 Pay & Confirm Booking", type="primary", use_container_width=True):
                    count = confirm_booking(match['match_id'], current_user_id)
                    if count > 0:
                        st.session_state["last_booking_id"] = f"CRIC-{uuid.uuid4().hex[:6].upper()}"
                        st.balloons()
                        st.rerun()
                    else:
                        st.error("Hold expired! Please select seats again.")
            else:
                st.info("Click any **🟢 Available** seat on the left to lock it for 5 minutes.")

        user_booked = [s for s in seats if s['status'] == 'BOOKED' and s['held_by_user_id'] == current_user_id]
        if user_booked:
            with st.container(border=True):
                st.subheader("🎫 Your Confirmed E-Tickets")
                booking_ref = st.session_state.get("last_booking_id", f"CRIC-{current_user_id}089")
                seat_list_str = ", ".join(f"{s['stand_name']} ({s['row_label']}{s['seat_number']})" for s in user_booked)

                st.success(
                    f"**OFFICIAL PASS • {booking_ref}**\n\n"
                    f"**Fan:** {current_user['full_name']}\n\n"
                    f"**Seats ({len(user_booked)}):** {seat_list_str}"
                )

                ticket_text = (
                    f"=== CRICPASS OFFICIAL E-TICKET ===\n"
                    f"Booking ID : {booking_ref}\n"
                    f"Match      : {match['match_title']}\n"
                    f"Venue      : {match['venue']}\n"
                    f"Date/Time  : {match_dt}\n"
                    f"Fan Name   : {current_user['full_name']} ({current_user['email']})\n"
                    f"Seats      : {seat_list_str}\n"
                    f"Status     : CONFIRMED\n"
                )
                st.download_button(
                    label="📥 Download E-Ticket (.txt)",
                    data=ticket_text,
                    file_name=f"{booking_ref}_ticket.txt",
                    mime="text/plain",
                    use_container_width=True
                )

with tab_admin:
    total_revenue = sum(float(s['price']) for s in seats if s['status'] == 'BOOKED')
    potential_revenue = sum(float(s['price']) for s in seats)
    occupancy_pct = (booked_count / total_seats * 100) if total_seats else 0

    with st.container(border=True):
        st.subheader(f"📊 Box Office Revenue — {match['match_title']}")
        r1, r2, r3 = st.columns(3)
        r1.metric("Confirmed Revenue", f"₹{total_revenue:,.2f}")
        r2.metric("Full House Potential", f"₹{potential_revenue:,.2f}")
        r3.metric("Stadium Occupancy", f"{occupancy_pct:.1f}%")

    admin_col1, admin_col2 = st.columns(2, gap="large")

    with admin_col1:
        with st.container(border=True):
            st.subheader("📅 Schedule a New Cricket Match")
            with st.form("new_match_form", clear_on_submit=True):
                new_title = st.text_input("Match Title", placeholder="e.g., India vs England - 2nd ODI")
                new_venue = st.text_input("Stadium Venue", value="Rajiv Gandhi International Stadium, Hyderabad")
                d_col, t_col = st.columns(2)
                new_date = d_col.date_input("Match Date", value=date(2027, 1, 15))
                new_time = t_col.time_input("Start Time", value=time(19, 0))

                if st.form_submit_button("➕ Create Match & Auto-Generate Seats", type="primary", use_container_width=True):
                    if new_title.strip() and new_venue.strip():
                        combined_dt = datetime.combine(new_date, new_time)
                        create_new_match(new_title.strip(), new_venue.strip(), combined_dt)
                        st.success(f"Match '{new_title}' created with all stadium seats ready!")
                        st.rerun()
                    else:
                        st.error("Please enter both a match title and venue.")

        with st.container(border=True):
            st.subheader("👤 Register New Fan Account")
            with st.form("new_user_form", clear_on_submit=True):
                fan_name = st.text_input("Full Name", placeholder="e.g., Virat Kohli")
                fan_email = st.text_input("Email Address", placeholder="e.g., virat@example.com")
                if st.form_submit_button("➕ Add Fan Account", use_container_width=True):
                    if fan_name.strip() and fan_email.strip():
                        try:
                            create_new_user(fan_name.strip(), fan_email.strip())
                            st.success(f"Added fan account: {fan_name}")
                            st.rerun()
                        except mysql.connector.IntegrityError:
                            st.error("That email is already registered.")
                    else:
                        st.error("Please fill in both name and email.")

    with admin_col2:
        with st.container(border=True):
            st.subheader("💰 Dynamic Stand Pricing")
            st.caption("Update ticket prices for any stadium stand in real time.")
            for stand in all_stands:
                p_col1, p_col2, p_col3 = st.columns([2, 1.5, 1])
                p_col1.markdown(f"**{stand['stand_name']}**")
                new_p = p_col2.number_input(
                    "Price (₹)",
                    min_value=100.0,
                    max_value=50000.0,
                    value=float(stand['price']),
                    step=100.0,
                    key=f"price_input_{stand['stand_id']}",
                    label_visibility="collapsed"
                )
                if p_col3.button("Save", key=f"save_price_{stand['stand_id']}", use_container_width=True):
                    update_stand_price(stand['stand_id'], new_p)
                    st.success(f"Updated {stand['stand_name']} to ₹{new_p:,.0f}")
                    st.rerun()
