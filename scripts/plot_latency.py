import pandas as pd
import matplotlib.pyplot as plt

RESULTS_FILE = "results.csv"

def plot_latency():
    try:
        df = pd.read_csv(RESULTS_FILE)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        plt.figure(figsize=(12, 6))
        
        # Plot cold starts as red dots
        cold_starts = df[df['coldStart'] == True]
        plt.scatter(cold_starts['timestamp'], cold_starts['latencyMs'], color='red', label='Cold Start', zorder=5)
        
        # Plot warm starts as blue dots
        warm_starts = df[df['coldStart'] == False]
        plt.scatter(warm_starts['timestamp'], warm_starts['latencyMs'], color='blue', alpha=0.5, label='Warm Start', zorder=4)
        
        # Plot moving average
        df['rolling_avg'] = df['latencyMs'].rolling(window=10, min_periods=1).mean()
        plt.plot(df['timestamp'], df['rolling_avg'], color='green', label='10-req Rolling Avg', linewidth=2)
        
        plt.title('Serverless Latency Analysis (Cold vs Warm Start)')
        plt.xlabel('Time')
        plt.ylabel('Latency (ms)')
        plt.legend()
        plt.grid(True)
        plt.xticks(rotation=45)
        plt.tight_layout()
        
        plt.savefig('latency_graph.png')
        print("Graph saved to latency_graph.png")
        
    except FileNotFoundError:
        print(f"Error: {RESULTS_FILE} not found. Run load_test.py first.")

if __name__ == "__main__":
    plot_latency()
