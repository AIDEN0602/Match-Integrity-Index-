import pandas as pd
import matplotlib.pyplot as plt
import os
import sys

# 기존 파일들에서 클래스와 설정 가져오기
try:
    from lol_match_analyzer import LoLMatchAnalyzer, API_KEY, REGION, CONTINENT
    from match_fixing_analyzer import MatchFixingAnalyzer
    from outlier_analyzer import OutlierAnalyzer
except ImportError as e:
    print("❌ 오류: 필수 파일이 누락되었습니다.")
    print(f"상세: {e}")
    print("lol_match_analyzer.py, match_fixing_analyzer.py, outlier_analyzer.py가 같은 폴더에 있는지 확인하세요.")
    sys.exit(1)

# 한글 폰트 설정 (Mac)
plt.rcParams['font.family'] = 'AppleGothic'
plt.rcParams['axes.unicode_minus'] = False

def draw_final_pie_chart(outlier_results_df, game_name):
    """최종 결론: 시스템 개입 vs 본인 캐리 파이 차트 생성"""
    if outlier_results_df is None or len(outlier_results_df) == 0:
        return

    self_carry = outlier_results_df['is_player_mvp'].sum()
    system_carry = (~outlier_results_df['is_player_mvp']).sum()
    
    if self_carry + system_carry == 0:
        return

    labels = ['Self Carry (내 실력)', 'System Carry (시스템 개입)']
    sizes = [self_carry, system_carry]
    colors = ['#4CAF50', '#FF5252'] # 초록(실력), 빨강(시스템)
    explode = (0.05, 0.05)

    plt.figure(figsize=(10, 8))
    plt.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%',
            startangle=90, pctdistance=0.85, explode=explode, shadow=True)
    
    # 도넛 차트 형태로 만들기
    centre_circle = plt.Circle((0,0),0.70,fc='white')
    fig = plt.gcf()
    fig.gca().add_artist(centre_circle)
    
    plt.title(f"{game_name} - 트롤 게임 승리 원인 분석\n(Who Carried the Troll Game?)", fontsize=15, fontweight='bold')
    plt.axis('equal')  
    plt.tight_layout()
    
    filename = f"{game_name}_final_conclusion.png"
    plt.savefig(filename, dpi=300)
    print(f"\n📊 최종 결론 파이 차트 저장 완료: {filename}")
    # plt.show() # 자동화를 위해 팝업은 생략 (필요시 주석 해제)

def main():
    print("=" * 70)
    print("     League of Legends: Match Fixing & Outlier Analysis Automation")
    print("     (데이터 수집 -> 트롤 지수 분석 -> 매칭 조작 검증 -> 최종 리포트)")
    print("=" * 70)

    # 1. 사용자 입력
    game_name = input("\n소환사 이름을 입력하세요 (예: Hide on bush): ").strip()
    tag_line = input("태그라인을 입력하세요 (예: KR1): ").strip()
    match_count = int(input("분석할 게임 수를 입력하세요 (기본 20, 권장 50+): ") or "20")

    # 2. [Step 1] 데이터 수집 (lol_match_analyzer.py)
    print("\n" + "▶" * 30)
    print(" [Step 1] 라이엇 API 데이터 수집 시작")
    print("▶" * 30)
    
    collector = LoLMatchAnalyzer(API_KEY, REGION, CONTINENT)
    df = collector.analyze_player(game_name, tag_line, match_count)

    if df.empty:
        print("❌ 데이터를 가져오지 못했습니다. 프로그램을 종료합니다.")
        return

    # CSV 자동 저장 (백업용)
    csv_filename = f"{game_name}_{tag_line}_matches.csv"
    df.to_csv(csv_filename, index=False, encoding='utf-8-sig')
    print(f"\n✓ 데이터 수집 완료 및 저장: {csv_filename}")

    # 3. [Step 2] 트롤 지수 및 매칭 픽싱 분석 (match_fixing_analyzer.py)
    print("\n" + "▶" * 30)
    print(" [Step 2] 트롤 지수(Troll Index) 및 Loser's Queue 분석")
    print("▶" * 30)

    fix_analyzer = MatchFixingAnalyzer(df)
    
    # 2-1. 트롤 지수 계산
    analyzed_df = fix_analyzer.calculate_troll_index()
    
    # 2-2. 하드 캐리 vs 픽싱 검증
    # 여기서 결과 멘트를 사용자의 요청대로 '구조적 패배' 강조형으로 출력
    fix_results = fix_analyzer.detect_hard_carry_vs_match_fixing(high_ti_percentile=80)
    
    # 2-3. 리포트 출력
    report = fix_analyzer.generate_report()
    print("\n" + report)
    
    # 2-4. 그래프 저장 (자동)
    graph_filename = f"{game_name}_{tag_line}_analysis_graph.png"
    fix_analyzer.visualize_analysis(save_path=graph_filename)
    
    # 4. [Step 3] Proxies vs Ground Truth 괴리 분석 (outlier_analyzer.py)
    print("\n" + "▶" * 30)
    print(" [Step 3] 지표와 결과의 괴리(Outlier) 및 시스템 개입 분석")
    print("▶" * 30)

    out_analyzer = OutlierAnalyzer(analyzed_df) # 트롤 지수가 포함된 DF 전달
    
    # 3-1. 고데스 트롤 탐지
    troll_wins_df = out_analyzer.detect_high_death_trolls(death_threshold=10)
    
    if len(troll_wins_df) > 0:
        # 3-2. 팀 퍼포먼스 분석
        outlier_results = out_analyzer.analyze_team_performance()
        
        # 3-3. 상세 리포트
        out_analyzer.generate_detailed_report(outlier_results)
        print("\n" + out_analyzer.generate_summary_report())
        
        # 3-4. [Bonus] 최종 결론 파이 차트 그리기
        draw_final_pie_chart(outlier_results, f"{game_name}_{tag_line}")
        
    else:
        print("\nℹ️ 고데스 트롤 승리 게임(괴리 데이터)이 발견되지 않아 Step 3 상세 분석을 건너뜁니다.")

    print("\n" + "=" * 70)
    print(" [완료] 모든 분석이 종료되었습니다.")
    print(f" 1. 원본 데이터: {csv_filename}")
    print(f" 2. 트롤 지수 그래프: {graph_filename}")
    if len(troll_wins_df) > 0:
        print(f" 3. 시스템 개입 파이 차트: {game_name}_{tag_line}_final_conclusion.png")
    print("=" * 70)

if __name__ == "__main__":
    main()