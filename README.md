🏏 CricPass — High-Concurrency Cricket Stadium Ticket Booking System

A full-stack stadium ticket reservation platform built with Python, Streamlit, and MySQL. Designed to handle high-concurrency flash-sale traffic without double-booking seats using Atomic Compare-And-Swap (CAS) updates, Optimistic Locking, and 5-minute TTL seat holds.

✨ Key Features

• Atomic Seat Locking & TTL Expiry: Clicking an available seat locks it exclusively for 5 minutes (held_until = NOW() + 5 MINUTE). Unpaid holds automatically release back into the live pool.
• Zero Double-Bookings (Optimistic Concurrency Control): Uses conditional row-level UPDATE statements with a version counter so simultaneous clicks on the same seat result in strictly 1 winner and 0 race-condition overlaps.
• Interactive Fan Booking Portal:
	• Multi-match selector with real-time seat availability across 4 tiered stadium stands (North Pavilion, South VIP Lounge, East Stand, West Stand).
	• Live checkout calculator with convenience fee breakdown and countdown timer.
	• Instant Official Entry Pass generation with downloadable .txt E-Ticket receipts.
• Box Office Admin Portal:
	• Live match revenue, full-house potential, and stadium occupancy metrics.
	• One-click match scheduler that automatically initializes seat inventory for new fixtures.
	• Dynamic stand ticket pricing and fan account registration.
• Multi-Threaded Concurrency Stress Test: Includes stress_test.py using threading.Barrier to simulate 20 concurrent users racing for the exact same seat at the exact same millisecond.

🏗️ System Architecture & Booking Flow

Show Code
Download diagram SVG

🗄️ Database Schema (MySQL)


Table	Purpose	Key Columns
users
	Registered fan accounts	user_id (PK), full_name, email (Unique)
matches
	Scheduled cricket fixtures	match_id (PK), match_title, venue, match_datetime
stands
	Stadium tiers & dynamic pricing	stand_id (PK), stand_name, price
seats
	Physical stadium layout	seat_id (PK), stand_id (FK), row_label, seat_number
match_seats
	Per-match live inventory & locking	match_seat_id (PK), match_id, seat_id, status, held_by_user_id, held_until, version

🗄️ Database Schema (MySQL)Export to Sheets

🚀 Getting Started


1. Prerequisites

• Python 3.10+
• MySQL Server 8.0+

2. Install Dependencies

bash
pip install streamlit mysql-connector-python
Use code with caution.

3. Setup MySQL Database

1. Open MySQL Workbench and execute schema.sql to create the cricket_booking database, tables, 4 stands, and 45 seats.
2. Update your MySQL credentials inside app.py and stress_test.py:python
password="YOUR_MYSQL_PASSWORD"
Use code with caution.

4. Run the Application

bash
streamlit run app.py
Use code with caution.
Open http://localhost:8501 in two separate browser tabs to test live multi-user seat locking.

5. Run the Concurrency Stress Test

bash
python stress_test.py
Use code with caution.
Sample Output:
text
=== FINAL VERIFICATION ===
Total Requests Fired : 20
Seats Locked (Won)   : 1  <-- Strictly 1 winner
Requests Blocked     : 19 <-- Safely rejected
Use code with caution.

🛠️ Tech Stack

• Frontend & App Framework: Python, Streamlit
• Relational Database: MySQL (InnoDB Row-Level Locking, Atomic Updates)
• Concurrency Testing: Python threading (Barrier, Lock)"# cricpass-ticket-booking" 
