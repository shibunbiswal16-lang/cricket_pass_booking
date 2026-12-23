import threading
import mysql.connector
import time

# --- CONFIGURATION ---
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": ""YOUR_MYSQL_PASSWORD"",  # <-- Replace with your MySQL password
    "database": "cricket_booking"
}

TARGET_MATCH_ID = 1
TARGET_SEAT_ID = 1
NUM_CONCURRENT_FANS = 20

# Barrier synchronizes all threads so they execute the SQL UPDATE at the exact same instant
start_barrier = threading.Barrier(NUM_CONCURRENT_FANS)
results = []
results_lock = threading.Lock()

def reset_target_seat():
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE match_seats
        SET status = 'AVAILABLE', held_by_user_id = NULL, held_until = NULL, version = 0
        WHERE match_id = %s AND seat_id = %s
    """, (TARGET_MATCH_ID, TARGET_SEAT_ID))
    conn.commit()
    cursor.close()
    conn.close()

def simulate_fan_click(fan_number):
    # Alternate between existing user_id 1 and 2
    user_id = 1 if fan_number % 2 == 1 else 2
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()

    # Wait until all 20 threads are ready at the starting line
    start_barrier.wait()
    t0 = time.perf_counter()

    cursor.execute("""
        UPDATE match_seats
        SET status = 'HELD',
            held_by_user_id = %s,
            held_until = DATE_ADD(NOW(), INTERVAL 5 MINUTE),
            version = version + 1
        WHERE match_id = %s AND seat_id = %s
          AND (status = 'AVAILABLE' OR (status = 'HELD' AND held_until < NOW()))
    """, (user_id, TARGET_MATCH_ID, TARGET_SEAT_ID))
    conn.commit()

    elapsed_ms = (time.perf_counter() - t0) * 1000
    won_seat = (cursor.rowcount == 1)

    with results_lock:
        results.append((fan_number, user_id, won_seat, elapsed_ms))

    cursor.close()
    conn.close()

if __name__ == "__main__":
    print(f"Preparing {NUM_CONCURRENT_FANS} simultaneous fans racing for Match {TARGET_MATCH_ID}, Seat {TARGET_SEAT_ID}...")
    reset_target_seat()

    threads = [
        threading.Thread(target=simulate_fan_click, args=(i,))
        for i in range(1, NUM_CONCURRENT_FANS + 1)
    ]

    for t in threads:
        t.start()
    for t in threads:
        t.join()

    winners = [r for r in results if r[2]]
    losers = [r for r in results if not r[2]]

    print("\n=== CONCURRENCY STRESS-TEST RESULTS ===")
    for fan_num, uid, won, ms in sorted(results, key=lambda x: x[3]):
        status_label = "WINNER (LOCKED SEAT)" if won else "BLOCKED (Seat Taken)"
        print(f"Fan #{fan_num:02d} (User ID {uid}) | {status_label:<22} | {ms:.2f} ms")

    print("\n=== FINAL VERIFICATION ===")
    print(f"Total Requests Fired : {NUM_CONCURRENT_FANS}")
    print(f"Seats Locked (Won)   : {len(winners)}  <-- Must be 1")
    print(f"Requests Blocked     : {len(losers)}  <-- Must be {NUM_CONCURRENT_FANS - 1}")
