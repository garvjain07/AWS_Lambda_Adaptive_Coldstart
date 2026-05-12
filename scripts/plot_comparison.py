import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

RESULTS_FILE = "results.csv"

def plot_comparison():
    try:
        df = pd.read_csv(RESULTS_FILE)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df['seconds'] = (df['timestamp'] - df['timestamp'].min()).dt.total_seconds()
        
        # Calculate rolling request rate (requests per second)
        # We'll use a 5-second window for visualization
        df = df.sort_values('seconds')
        df['rate'] = df.rolling('5s', on='timestamp')['latencyMs'].count() / 5.0

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10), sharex=True)

        # --- Subplot 1: Latency Analysis ---
        # Plot adaptive results
        ax1.scatter(df['timestamp'], df['clientLatencyMs'], color='blue', alpha=0.3, label='Adaptive (Our Solution)', s=10)
        
        # Plot cold starts as distinct markers
        cold = df[df['coldStart'] == True]
        ax1.scatter(cold['timestamp'], cold['clientLatencyMs'], color='red', marker='x', label='Cold Start Detected', zorder=5)

        # Highlight thresholds
        ax1.set_ylabel('Latency (ms)')
        ax1.set_title('Latency Comparison: Adaptive Prewarming Performance')
        ax1.legend(loc='upper right')
        ax1.grid(True, linestyle='--', alpha=0.7)

        # --- Subplot 2: Adaptive Trigger Logic ---
        ax2.plot(df['timestamp'], df['rate'], color='green', label='Request Rate (req/sec)', linewidth=2)
        
        # Draw Threshold Lines
        ax2.axhline(y=10, color='orange', linestyle='--', label='Prewarm ON (>10 req/s)')
        ax2.axhline(y=2, color='purple', linestyle='--', label='Prewarm OFF (<2 req/s)')
        
        # Highlight regions
        ax2.fill_between(df['timestamp'], 0, df['rate'], where=(df['rate'] > 10), color='orange', alpha=0.2, label='Active Prewarming')
        
        ax2.set_ylabel('Request Rate (req/s)')
        ax2.set_xlabel('Time')
        ax2.set_title('Adaptive Controller: Threshold Triggering Logic')
        ax2.legend(loc='upper left')
        ax2.grid(True, linestyle='--', alpha=0.7)

        plt.tight_layout()
        plt.savefig('comparison_analysis.png')
        print("Comparison graph saved to comparison_analysis.png")

        # --- Subplot 3: Cost-Efficiency Visualization ---
        plt.figure(figsize=(10, 6))
        
        # Static Prewarming: Constant warmup invocations every minute
        # Adaptive: Warmup only during burst
        time_elapsed_min = (df['seconds'].max() - df['seconds'].min()) / 60
        static_warmups = time_elapsed_min * 60 # 1 per sec if truly static prewarming
        # Our controller fires 5 concurrent warmups every minute if rate > 10
        # Let's count how many minutes had rate > 10
        minutes_above_10 = df[df['rate'] > 10]['timestamp'].dt.floor('min').nunique()
        adaptive_warmups = minutes_above_10 * 5
        
        categories = ['Static Prewarming (Paper)', 'Adaptive Threshold (Our Solution)']
        warmup_counts = [static_warmups, adaptive_warmups]
        
        plt.bar(categories, warmup_counts, color=['gray', 'blue'])
        plt.ylabel('Estimated Warming Overhead (Invocations)')
        plt.title('Cost-Efficiency: Static vs Adaptive Prewarming Overhead')
        for i, v in enumerate(warmup_counts):
            plt.text(i, v + 0.5, str(int(v)), ha='center', fontweight='bold')
        
        plt.tight_layout()
        plt.savefig('cost_comparison.png')
        print("Cost comparison bar chart saved to cost_comparison.png")

        # --- Subplot 4: Cumulative Cost Over Time ---
        plt.figure(figsize=(12, 6))
        
        # Calculate cumulative costs over time
        # Assume each warmup invocation costs ₹0.05
        UNIT_COST = 0.05 
        
        # Static: 60 warmups per minute (1 per sec)
        # We'll calculate it step by step over the seconds
        df['static_cost_cum'] = df['seconds'] * (60/60) * UNIT_COST 
        
        # Adaptive: 5 warmups per minute only when rate > 10
        # We need to calculate cumulative adaptive warmups
        # Let's find minutes where rate > 10
        df['is_burst'] = (df['rate'] > 10).astype(int)
        # Cumulative burst minutes (approximate by looking at seconds)
        df['adaptive_warmups_cum'] = (df['is_burst'].cumsum() / df['rate'].mean()) * (5/60) # Simplified projection
        # Actually, let's do it better:
        adaptive_costs = []
        current_adaptive_warmups = 0
        last_min = -1
        for i, row in df.iterrows():
            current_min = int(row['seconds'] / 60)
            if current_min > last_min:
                if row['rate'] > 10:
                    current_adaptive_warmups += 5
                last_min = current_min
            adaptive_costs.append(current_adaptive_warmups * UNIT_COST)
        
        df['adaptive_cost_cum'] = adaptive_costs

        plt.plot(df['timestamp'], df['static_cost_cum'], color='red', linestyle='--', label='Static Prewarming Cost (Paper)')
        plt.plot(df['timestamp'], df['adaptive_cost_cum'], color='blue', linewidth=2, label='Adaptive Prewarming Cost (Our Solution)')
        
        plt.fill_between(df['timestamp'], df['adaptive_cost_cum'], df['static_cost_cum'], color='green', alpha=0.1, label='Cost Savings')
        
        plt.title('Economic Analysis: Cumulative Infrastructure Cost Comparison')
        plt.xlabel('Time')
        plt.ylabel('Estimated Cost (Rupees)')
        plt.legend()
        plt.grid(True, linestyle='--', alpha=0.6)
        plt.tight_layout()
        plt.savefig('cumulative_cost_analysis.png')
        print("Cumulative cost analysis graph saved to cumulative_cost_analysis.png")

    except Exception as e:
        print(f"Error during plotting: {e}")

if __name__ == "__main__":
    plot_comparison()
