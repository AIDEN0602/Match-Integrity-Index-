import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
import sys

# Import match fixing analyzer for troll index calculation
from match_fixing_analyzer import MatchFixingAnalyzer

# Font settings for English (no Korean needed)
plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False

def regenerate_tier_comparison():
    print("=" * 70)
    print("      Regenerating Tier Comparison Graph (English)")
    print("=" * 70)

    # Find all CSV files
    csv_files = [f for f in os.listdir('.') if f.endswith('_matches.csv')]

    if not csv_files:
        print("\n❌ No CSV files found!")
        print("Please run lol_match_analyzer.py first to collect data.")
        return

    print(f"\n✓ Found {len(csv_files)} CSV files")

    # Define tier groups
    tier_mapping = {
        # Low tier
        "DaKillerLedgend": "Low (Silver-)",
        "vex1994": "Low (Silver-)",
        "JohnoKillTheOreo": "Low (Silver-)",

        # Mid tier
        "gunnerista": "Mid (Emerald-)",
        "BINGBING": "Mid (Emerald-)",
        "XXLCARROT": "Mid (Emerald-)",

        # High tier
        "rovex": "High (GM-)",
        "fakelove": "High (GM-)",
        "Jtdb": "High (GM-)",

        # Challenger
        "white space": "Challenger",
        "DARKWINGS": "Challenger",
        "Kenvi": "Challenger",
    }

    all_data = []

    for csv_file in csv_files:
        print(f"\nProcessing: {csv_file}")

        # Extract player name from filename
        player_name = csv_file.replace('_matches.csv', '').split('_')[0]

        # Check if this player is in our tier mapping
        tier = None
        for mapped_name, mapped_tier in tier_mapping.items():
            if mapped_name.lower() in csv_file.lower():
                tier = mapped_tier
                player_name = mapped_name
                break

        if tier is None:
            print(f"  ⚠️ Skipping (not in tier mapping)")
            continue

        # Load data
        df = pd.read_csv(csv_file)

        # Calculate MII if not present
        if 'troll_index' not in df.columns:
            print(f"  Calculating MII for {player_name}...")
            analyzer = MatchFixingAnalyzer(df)
            df = analyzer.calculate_troll_index()

        # Add tier and player info
        df['tier_group'] = tier
        df['player_name'] = player_name
        all_data.append(df)

        print(f"  ✓ Added {len(df)} games from {player_name} ({tier})")

    if not all_data:
        print("\n❌ No valid data found!")
        return

    # Merge all data
    final_df = pd.concat(all_data, ignore_index=True)
    print(f"\n✓ Total: {len(final_df)} games from {len(all_data)} players")

    # Generate visualization
    create_english_charts(final_df)

def create_english_charts(df):
    """Create English version of tier comparison charts"""
    plt.figure(figsize=(18, 12))
    plt.suptitle('Tier-based Match Integrity Index (MII) and Win Rate Correlation Analysis',
                 fontsize=20, fontweight='bold')

    # Tier order
    tier_order = ["Low (Silver-)", "Mid (Emerald-)", "High (GM-)", "Challenger"]

    # 1. MII Distribution by Tier
    plt.subplot(2, 2, 1)
    sns.boxplot(x='tier_group', y='troll_index', data=df, order=tier_order, palette="viridis")
    plt.title('MII Distribution by Tier\n(Hypothesis: Should be lower & stable in higher tiers)',
              fontsize=12)
    plt.ylabel('Match Integrity Index (MII)')
    plt.xlabel('Tier Group')
    plt.grid(axis='y', alpha=0.3)

    # 2. Win Rate in High MII Games
    plt.subplot(2, 2, 2)
    high_troll_df = df[df['troll_index'] >= 60]

    if not high_troll_df.empty:
        win_rates = high_troll_df.groupby('tier_group')['win'].mean() * 100
        available_tiers = [t for t in tier_order if t in win_rates.index]
        win_rates = win_rates.reindex(available_tiers)

        sns.barplot(x=win_rates.index, y=win_rates.values, palette="magma")
        plt.title('Win Rate with High MII Team (MII > 60)\nSystem Resistance Test', fontsize=12)
        plt.ylabel('Win Rate (%)')
        plt.xlabel('Tier Group')
        plt.axhline(50, color='red', linestyle='--', label='50% baseline')
        plt.legend()

        for i, v in enumerate(win_rates.values):
            plt.text(i, v + 1, f"{v:.1f}%", ha='center', fontweight='bold')
    else:
        plt.text(0.5, 0.5, "No high MII data available",
                ha='center', va='center', fontsize=12)
        plt.title('Win Rate with High MII Team (MII > 60)', fontsize=12)

    # 3. MII vs KDA Scatter Plot
    plt.subplot(2, 1, 2)
    sns.scatterplot(x='troll_index', y='kda', hue='tier_group', style='win',
                    hue_order=tier_order, data=df, s=100, alpha=0.7)
    plt.title('MII vs KDA Correlation (by Tier)', fontsize=14)
    plt.xlabel('Match Integrity Index (Higher = Worse Team Performance)')
    plt.ylabel('Player KDA')
    plt.axvline(60, color='red', linestyle='--', linewidth=2, label='Danger Zone (MII=60)')
    plt.legend(bbox_to_anchor=(1.05, 1), loc=2, borderaxespad=0.)
    plt.grid(True, alpha=0.3)

    plt.tight_layout()

    # Save with English filename
    output_file = 'tier_comparison_result_english.png'
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"\n📊 Analysis complete!")
    print(f"✓ Graph saved as '{output_file}'")

    # Generate text summary
    print("\n" + "=" * 70)
    print("SUMMARY STATISTICS")
    print("=" * 70)

    for tier in ["Low (Silver-)", "Mid (Emerald-)", "High (GM-)", "Challenger"]:
        tier_data = df[df['tier_group'] == tier]
        if len(tier_data) > 0:
            avg_ti = tier_data['troll_index'].mean()
            win_rate = tier_data['win'].mean() * 100
            high_ti = tier_data[tier_data['troll_index'] >= 60]
            high_ti_wr = (high_ti['win'].mean() * 100) if len(high_ti) > 0 else 0

            print(f"\n{tier}:")
            print(f"  Games: {len(tier_data)}")
            print(f"  Avg MII: {avg_ti:.2f}")
            print(f"  Overall Win Rate: {win_rate:.1f}%")
            print(f"  High MII Games (>60): {len(high_ti)}")
            print(f"  High MII Win Rate: {high_ti_wr:.1f}%")

    print("\n" + "=" * 70)

if __name__ == "__main__":
    try:
        regenerate_tier_comparison()
    except KeyboardInterrupt:
        print("\n\nProcess interrupted by user.")
    except Exception as e:
        print(f"\n❌ Error occurred: {e}")
        import traceback
        traceback.print_exc()
