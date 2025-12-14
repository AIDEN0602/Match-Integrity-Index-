import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import sys
import os

# 기존 분석기 가져오기
try:
    from lol_match_analyzer import LoLMatchAnalyzer, API_KEY, REGION, CONTINENT
    from match_fixing_analyzer import MatchFixingAnalyzer
except ImportError:
    print("❌ 필수 파일(lol_match_analyzer.py, match_fixing_analyzer.py)이 없습니다.")
    sys.exit(1)

# 한글 폰트 설정 (Mac: AppleGothic, Windows: Malgun Gothic)
if sys.platform == 'darwin':
    plt.rcParams['font.family'] = 'AppleGothic'
else:
    plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

def run_tier_analysis():
    print("=" * 70)
    print("      [Tier-based Match Fixing Comparison Analyzer]")
    print("=" * 70)

    # 1. Player list
    players = [
        # Group A: Low Elo (Silver Under)
        {"name": "DaKillerLedgend", "tag": "NA1", "tier": "Low (Silver-)"},
        {"name": "vex1994", "tag": "NA1", "tier": "Low (Silver-)"},
        {"name": "JohnoKillTheOreo", "tag": "NA1", "tier": "Low (Silver-)"},

        # Group B: Mid Elo (Emerald Under)
        {"name": "gunnerista", "tag": "NA1", "tier": "Mid (Emerald-)"},
        {"name": "BINGBING", "tag": "DORA", "tier": "Mid (Emerald-)"},
        {"name": "XXLCARROT", "tag": "NA2", "tier": "Mid (Emerald-)"},

        # Group C: High Elo (Grandmaster Under)
        {"name": "rovex", "tag": "AX3", "tier": "High (GM-)"},
        {"name": "fakelove", "tag": "2006", "tier": "High (GM-)"},
        {"name": "Jtdb", "tag": "GGEZ", "tier": "High (GM-)"},

        # Group D: Apex Elo (Challenger)
        {"name": "white space", "tag": "kimmy", "tier": "Challenger"},
        {"name": "DARKWINGS", "tag": "NA3", "tier": "Challenger"},
        {"name": "Kenvi", "tag": "000", "tier": "Challenger"},
    ]

    print(f"\nStarting analysis for {len(players)} players.")
    print("Select data collection mode:")
    print("1: Auto-analyze 12 players listed in code")
    print("2: Manually input player names")
    choice = input("Choice >> ")

    if choice == '2':
        # Manual input
        players = []
        tiers = ["Low (Silver-)", "Mid (Emerald-)", "High (GM-)", "Challenger"]
        for tier in tiers:
            print(f"\n--- Enter 3 players for {tier} tier ---")
            for i in range(3):
                name = input(f"{tier} Player {i+1} name: ")
                tag = input(f"{tier} Player {i+1} tag: ")
                players.append({"name": name, "tag": tag, "tier": tier})

    # Data collection
    all_data = []
    analyzer = LoLMatchAnalyzer(API_KEY, REGION, CONTINENT)

    # Number of matches to analyze
    MATCH_COUNT = 100

    for p in players:
        print(f"\n[{p['tier']}] Collecting data for {p['name']}#{p['tag']}...")
        try:
            df = analyzer.analyze_player(p['name'], p['tag'], match_count=MATCH_COUNT)

            if not df.empty:
                # Calculate MII
                fix_analyzer = MatchFixingAnalyzer(df)
                df_analyzed = fix_analyzer.calculate_troll_index()

                # Add tier info and player name
                df_analyzed['tier_group'] = p['tier']
                df_analyzed['player_name'] = p['name']
                all_data.append(df_analyzed)
            else:
                print(f"⚠️ No data found for {p['name']} or no match history.")
        except Exception as e:
            print(f"❌ Error processing {p['name']}: {e}")

    if not all_data:
        print("No data available for analysis.")
        return

    # Merge all data
    final_df = pd.concat(all_data, ignore_index=True)

    # Save combined data to CSV
    output_csv = 'tier_comparison_combined_data.csv'
    final_df.to_csv(output_csv, index=False, encoding='utf-8-sig')
    print(f"\n✓ Combined data saved to '{output_csv}'")
    print(f"  Total games: {len(final_df)}")
    print(f"  Players: {final_df['player_name'].nunique()}")

    # === Visualization ===
    # Save both Korean and English versions
    create_comparison_charts(final_df, language='korean')
    create_comparison_charts(final_df, language='english')

def create_comparison_charts(df, language='english'):
    """Create comparison charts in specified language"""
    plt.figure(figsize=(18, 12))

    # Tier order
    tier_order = ["Low (Silver-)", "Mid (Emerald-)", "High (GM-)", "Challenger"]

    # Language-specific text
    if language == 'korean':
        title_main = '티어별 매칭 무결성 지수 (MII) 및 승패 상관관계 분석'
        title_1 = '티어별 MII 분포 (가설: 상위 티어일수록 낮고 일정해야 함)'
        ylabel_1 = '매칭 무결성 지수 (MII)'
        title_2 = '높은 MII 팀(MII > 60)을 만났을 때 승률 (시스템 저항력)'
        ylabel_2 = '승률 (%)'
        title_3 = 'MII와 KDA 상관관계 (티어별)'
        xlabel_3 = 'MII (높을수록 팀이 못함)'
        ylabel_3 = '본인 KDA'
        no_data_msg = "높은 MII 데이터가 없습니다"
        filename = 'tier_comparison_result_korean.png'
    else:  # English
        title_main = 'Tier-based Match Integrity Index (MII) and Win Rate Correlation Analysis'
        title_1 = 'MII Distribution by Tier\n(Hypothesis: Should be lower & stable in higher tiers)'
        ylabel_1 = 'Match Integrity Index (MII)'
        title_2 = 'Win Rate with High MII Team (MII > 60) - System Resistance'
        ylabel_2 = 'Win Rate (%)'
        title_3 = 'MII vs KDA Correlation (by Tier)'
        xlabel_3 = 'MII (Higher = Worse Team)'
        ylabel_3 = 'Player KDA'
        no_data_msg = "No high MII data available"
        filename = 'tier_comparison_result_english.png'

    plt.suptitle(title_main, fontsize=20, fontweight='bold')

    # 1. Average MII by Tier (Box Plot)
    plt.subplot(2, 2, 1)
    sns.boxplot(x='tier_group', y='troll_index', data=df, order=tier_order, palette="viridis")
    plt.title(title_1, fontsize=11)
    plt.ylabel(ylabel_1)
    plt.grid(axis='y', alpha=0.3)

    # 2. Win Rate in High MII Games (>60) by Tier
    plt.subplot(2, 2, 2)
    high_troll_df = df[df['troll_index'] >= 60]

    if not high_troll_df.empty:
        win_rates = high_troll_df.groupby('tier_group')['win'].mean() * 100
        available_tiers = [t for t in tier_order if t in win_rates.index]
        win_rates = win_rates.reindex(available_tiers)

        sns.barplot(x=win_rates.index, y=win_rates.values, palette="magma")
        plt.title(title_2, fontsize=11)
        plt.ylabel(ylabel_2)
        plt.axhline(50, color='red', linestyle='--', label='50%')

        for i, v in enumerate(win_rates.values):
            plt.text(i, v + 1, f"{v:.1f}%", ha='center', fontweight='bold')
    else:
        plt.text(0.5, 0.5, no_data_msg, ha='center', transform=plt.gca().transAxes)

    # 3. MII vs KDA by Tier (Scatter)
    plt.subplot(2, 1, 2)
    sns.scatterplot(x='troll_index', y='kda', hue='tier_group', style='win',
                    hue_order=tier_order, data=df, s=100, alpha=0.7)
    plt.title(title_3, fontsize=13)
    plt.xlabel(xlabel_3)
    plt.ylabel(ylabel_3)
    plt.axvline(60, color='red', linestyle='--', label='Danger Zone (MII=60)')
    plt.legend(bbox_to_anchor=(1.05, 1), loc=2, borderaxespad=0.)
    plt.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(filename, dpi=300)
    print(f"\n📊 Analysis complete! Graph saved as '{filename}'.")

if __name__ == "__main__":
    run_tier_analysis()