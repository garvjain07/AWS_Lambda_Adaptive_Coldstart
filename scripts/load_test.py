import sys
import time
import requests
import csv
import threading
from datetime import datetime

# Usage: python load_test.py <API_URL>

if len(sys.argv) < 2:
    print("Usage: python load_test.py <API_URL>")
    sys.exit(1)

API_URL = sys.argv[1]
RESULTS_FILE = "results.csv"

def send_request():
    try:
        response = requests.get(API_URL, timeout=10)
        data = response.json()
        latency = data.get("latencyMs", 0)
        cold_start = data.get("coldStart", False)
        cache_hit = data.get("cacheHit", False)
        
        # Also record client-side latency
        client_latency = response.elapsed.total_seconds() * 1000
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        with open(RESULTS_FILE, mode='a', newline='') as file:
            writer = csv.writer(file)
            writer.writerow([timestamp, latency, client_latency, cold_start, cache_hit])
            
        print(f"[{timestamp}] Latency: {latency}ms (Client: {client_latency:.0f}ms) | ColdStart: {cold_start} | CacheHit: {cache_hit}")
    except Exception as e:
        print(f"Request failed: {e}")

def run_load_test(duration_sec, rate_per_sec):
    print(f"--- Starting Load Test: {rate_per_sec} req/sec for {duration_sec} sec ---")
    start_time = time.time()
    while time.time() - start_time < duration_sec:
        threads = []
        for _ in range(rate_per_sec):
            t = threading.Thread(target=send_request)
            t.start()
            threads.append(t)
        
        for t in threads:
            t.join()
        
        # Sleep for the remainder of the second to maintain the rate
        elapsed_this_second = time.time() % 1
        time.sleep(max(0, 1.0 - elapsed_this_second))

if __name__ == "__main__":
    # Initialize CSV header
    with open(RESULTS_FILE, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["timestamp", "latencyMs", "clientLatencyMs", "coldStart", "cacheHit"])

    print("Phase 1: Low Load (1 req/sec) to simulate infrequent usage and trigger cold starts")
    run_load_test(duration_sec=30, rate_per_sec=1)
    
    print("\nWaiting 60 seconds to allow PrewarmController to evaluate... (Should not prewarm)")
    time.sleep(60)
    
    print("\nPhase 2: Burst Load (20 req/sec) to trigger prewarming logic")
    run_load_test(duration_sec=60, rate_per_sec=20)
    
    print("\nWaiting 60 seconds to allow PrewarmController to enable prewarming...")
    time.sleep(60)
    
    print("\nPhase 3: Verify Prewarming (1 req/sec) - Should hit warm environments")
    run_load_test(duration_sec=30, rate_per_sec=1)
    
    print("\nLoad test complete. Results saved to results.csv.")
