import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import sys

# Set Font for English
plt.rcParams['font.family'] = 'sans-serif'
if sys.platform == 'darwin':
    plt.rcParams['font.family'] = 'AppleGothic'
plt.rcParams['axes.unicode_minus'] = False

def regenerate_from_csv():
    """Regenerate graph from existing CSV file"""
    print("=" * 70)
    print("      Regenerating Graph from CSV")
    print("=" * 70)

    csv_file = 'game_count_comparison_data.csv'

    try:
        # Load CSV
        df = pd.read_csv(csv_file)
        print(f"\n✓ Loaded data from '{csv_file}'")
        print(f"  Total games: {len(df)}")
        print(f"  Players: {df['player_name'].nunique() if 'player_name' in df.columns else 'N/A'}")

        # Generate visualization
        create_english_charts(df)

    except FileNotFoundError:
        print(f"\n❌ Error: '{csv_file}' not found!")
        print("Please run game_count_comparison.py first to collect data.")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

def create_english_charts(df):
    """Create English version charts"""
    plt.figure(figsize=(14, 6))
    plt.suptitle('Game Count Comparison: Match Integrity Index (MII) Analysis', fontsize=16, fontweight='bold')

    # 1. MII Distribution (Violin Plot)
    plt.subplot(1, 2, 1)
    sns.violinplot(y='troll_index', data=df, color='skyblue', inner='quartile')
    plt.title('MII Distribution (Sample Group)')
    plt.ylabel('Match Integrity Index (MII)')
    plt.ylim(0, 100)
    plt.axhline(50, color='red', linestyle='--', label='Avg Baseline (50)')
    plt.legend(loc='upper right')
    plt.grid(axis='y', alpha=0.3)

    # 2. Win Rate in High MII Games (MII >= 60)
    plt.subplot(1, 2, 2)
    high_troll_df = df[df['troll_index'] >= 60]

    if not high_troll_df.empty:
        win_rate = high_troll_df['win'].mean() * 100

        # Draw Bar Chart
        ax = sns.barplot(x=['High MII Games (MII ≥ 60)'], y=[win_rate], color='coral')

        plt.title(f'Win Rate in High MII Games: {win_rate:.1f}%')
        plt.ylabel('Win Rate (%)')
        plt.ylim(0, 100)

        # Reference Lines
        plt.axhline(20, color='red', linestyle='--', label='Loser\'s Queue Threshold (~20%)')
        plt.axhline(50, color='green', linestyle=':', label='Expected Fair Win Rate (50%)')
        plt.legend()

        # Add text label
        for i, v in enumerate([win_rate]):
            ax.text(i, v + 2, f"{v:.1f}%", ha='center', fontweight='bold', fontsize=14)
    else:
        plt.text(0.5, 0.5, "No High MII Games Found", ha='center', fontsize=12, transform=plt.gca().transAxes)
        plt.title('Win Rate in High MII Games')

    plt.tight_layout()
    output_file = 'game_count_comparison_english.png'
    plt.savefig(output_file, dpi=300)
    print(f"\n✅ Analysis Complete! Graph saved as '{output_file}'")

    # Print statistics
    print("\n" + "=" * 70)
    print("STATISTICS")
    print("=" * 70)
    print(f"\nTotal Games: {len(df)}")
    print(f"Overall Win Rate: {df['win'].mean() * 100:.1f}%")
    print(f"Average MII: {df['troll_index'].mean():.2f}")

    high_ti_count = len(high_troll_df)
    print(f"\nHigh MII Games (≥60): {high_ti_count}")
    if high_ti_count > 0:
        high_ti_wr = high_troll_df['win'].mean() * 100
        print(f"High MII Win Rate: {high_ti_wr:.1f}%")

        if high_ti_wr < 20:
            print("\n🚨 LOSER'S QUEUE STRONGLY SUSPECTED!")
        elif high_ti_wr < 30:
            print("\n⚠️  Loser's Queue Possible")
        elif high_ti_wr < 40:
            print("\n📉 Low win rate in high MII games")
        else:
            print("\n✓ Normal range")

    print("=" * 70)

if __name__ == "__main__":
    try:
        regenerate_from_csv()
    except KeyboardInterrupt:
        print("\n\nProcess interrupted by user.")
