import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import sys

# Import existing modules
try:
    from lol_match_analyzer import LoLMatchAnalyzer, API_KEY, REGION, CONTINENT
    from match_fixing_analyzer import MatchFixingAnalyzer
except ImportError:
    print("❌ Error: Missing required files (lol_match_analyzer.py, match_fixing_analyzer.py).")
    sys.exit(1)

# Set Font for English
plt.rcParams['font.family'] = 'sans-serif'
if sys.platform == 'darwin':
    plt.rcParams['font.family'] = 'AppleGothic' # Fallback for Mac
plt.rcParams['axes.unicode_minus'] = False

def run_sample_size_analysis():
    print("=" * 70)
    print("      [Game Count Comparison Analysis]")
    print("      Analyzing Sample Group (50 Games)")
    print("=" * 70)

    # Updated Player List
    players = [
        {"name": "Deathcraftian21", "tag": "61213", "games": "Sample Group"},
        {"name": "Abevel", "tag": "1227", "games": "Sample Group"},
        {"name": "Ｊａｎｎｉｅ", "tag": "0411", "games": "Sample Group"},
        {"name": "Paul Roamer", "tag": "SUP", "games": "Sample Group"},
    ]

    print(f"\nStarting analysis for {len(players)} players (Target: 50 Games each).")
    print("Using the pre-defined player list.")
    
    all_data = []
    analyzer = LoLMatchAnalyzer(API_KEY, REGION, CONTINENT)
    
    # Set Match Count to 50
    MATCH_COUNT = 50

    for p in players:
        print(f"\nProcessing: {p['name']}#{p['tag']}...")
        try:
            df = analyzer.analyze_player(p['name'], p['tag'], match_count=MATCH_COUNT)
            
            if not df.empty:
                fix_analyzer = MatchFixingAnalyzer(df)
                # Calculate MII
                df_analyzed = fix_analyzer.calculate_troll_index()
                
                # Add Group/Name info
                df_analyzed['group'] = "Comparison Group (50 Games)"
                df_analyzed['player_name'] = p['name']
                all_data.append(df_analyzed)
            else:
                print(f"⚠️ No data found for {p['name']}")
                
        except Exception as e:
            print(f"❌ Error processing {p['name']}: {e}")

    if not all_data:
        print("No data available for analysis.")
        return

    # Merge Data
    final_df = pd.concat(all_data, ignore_index=True)
    
    # ★★★ [추가된 부분] CSV 파일 저장 ★★★
    csv_filename = 'game_count_comparison_data.csv'
    final_df.to_csv(csv_filename, index=False, encoding='utf-8-sig')
    print(f"\n✅ Data saved successfully: {csv_filename}")

    # === Visualization ===
    create_english_charts(final_df)

def create_english_charts(df):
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
        plt.text(0.5, 0.5, "No High MII Games Found", ha='center', fontsize=12)
        plt.title('Win Rate in High MII Games')

    plt.tight_layout()
    plt.savefig('game_count_comparison_english.png', dpi=300)
    print("\n✅ Analysis Complete! Graph saved as 'game_count_comparison_english.png'")
    # plt.show()

if __name__ == "__main__":
    run_sample_size_analysis()