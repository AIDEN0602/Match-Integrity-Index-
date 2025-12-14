import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, Tuple
import warnings
warnings.filterwarnings('ignore')

# 한글 폰트 설정 (Mac)
plt.rcParams['font.family'] = 'AppleGothic'
plt.rcParams['axes.unicode_minus'] = False

class MatchFixingAnalyzer:
    """매칭 픽싱 가설 검증 분석 클래스"""

    def __init__(self, df: pd.DataFrame):
        """
        Args:
            df: lol_match_analyzer.py에서 생성된 데이터프레임
        """
        self.df = df.copy()
        self.analyzed_df = None

    def calculate_troll_index(self,
                            death_weight: float = 3.0,
                            kda_weight: float = 2.0,
                            damage_weight: float = 1.5) -> pd.DataFrame:
        """
        매칭 무결성 지수(Match Integrity Index, MII) 계산

        Args:
            death_weight: 데스 가중치 (높을수록 페널티 증가)
            kda_weight: KDA 가중치 (높을수록 좋은 플레이 보상)
            damage_weight: 딜량 가중치 (높을수록 딜량 중요도 증가)

        Returns:
            MII가 추가된 데이터프레임
        """
        print("=" * 60)
        print("매칭 무결성 지수(Match Integrity Index, MII) 계산 중...")
        print("=" * 60)

        # 아군 평균 딜량 정규화 (0~1 범위)
        max_damage = self.df['teammate_avg_damage'].max()
        min_damage = self.df['teammate_avg_damage'].min()

        if max_damage != min_damage:
            normalized_damage = (self.df['teammate_avg_damage'] - min_damage) / (max_damage - min_damage)
        else:
            normalized_damage = 0.5

        # MII 계산
        # 높을수록 팀이 못한 것 (데스 많고, KDA 낮고, 딜량 적음)
        mii_score = (
            (self.df['teammate_avg_deaths'] * death_weight) -
            (self.df['teammate_avg_kda'] * kda_weight) -
            (normalized_damage * damage_weight * 10)  # 스케일 조정
        )

        # 0~100 점수로 정규화
        max_score = mii_score.max()
        min_score = mii_score.min()

        if max_score != min_score:
            self.df['troll_index'] = ((mii_score - min_score) / (max_score - min_score)) * 100
        else:
            self.df['troll_index'] = 50

        self.analyzed_df = self.df

        print(f"\nMII 통계:")
        print(f"  평균: {self.df['troll_index'].mean():.2f}")
        print(f"  중앙값: {self.df['troll_index'].median():.2f}")
        print(f"  최소값: {self.df['troll_index'].min():.2f}")
        print(f"  최대값: {self.df['troll_index'].max():.2f}")

        return self.analyzed_df

    def analyze_correlation(self, high_ti_percentile: int = 80) -> Dict:
        """
        MII와 승패 상관관계 분석

        Args:
            high_ti_percentile: 높은 MII로 간주할 백분위수 (기본: 상위 20%)

        Returns:
            분석 결과 딕셔너리
        """
        print("\n" + "=" * 60)
        print(f"상위 {100-high_ti_percentile}% MII 게임 분석")
        print("=" * 60)

        if self.analyzed_df is None:
            raise ValueError("먼저 calculate_troll_index()를 실행해주세요.")

        # 상위 MII 기준점 계산
        ti_threshold = self.analyzed_df['troll_index'].quantile(high_ti_percentile / 100)

        # 높은 MII 게임 필터링
        high_ti_games = self.analyzed_df[self.analyzed_df['troll_index'] >= ti_threshold].copy()

        # 승패 비율 계산
        total_high_ti = len(high_ti_games)
        wins = high_ti_games['win'].sum()
        losses = total_high_ti - wins

        win_rate = (wins / total_high_ti * 100) if total_high_ti > 0 else 0

        print(f"\nMII >= {ti_threshold:.2f}인 게임:")
        print(f"  총 게임 수: {total_high_ti}개")
        print(f"  승리: {wins}게임 ({win_rate:.1f}%)")
        print(f"  패배: {losses}게임 ({100-win_rate:.1f}%)")

        # 전체 승률과 비교
        overall_win_rate = (self.analyzed_df['win'].sum() / len(self.analyzed_df) * 100)
        print(f"\n비교:")
        print(f"  전체 승률: {overall_win_rate:.1f}%")
        print(f"  높은 MII 게임 승률: {win_rate:.1f}%")
        print(f"  차이: {win_rate - overall_win_rate:.1f}%p")

        return {
            'ti_threshold': ti_threshold,
            'high_ti_games': high_ti_games,
            'total_games': total_high_ti,
            'wins': wins,
            'losses': losses,
            'win_rate': win_rate,
            'overall_win_rate': overall_win_rate
        }

    def detect_hard_carry_vs_match_fixing(self, high_ti_percentile: int = 80) -> pd.DataFrame:
        """
        하드 캐리 vs 매칭 픽싱 검증

        Args:
            high_ti_percentile: 높은 MII로 간주할 백분위수

        Returns:
            분석 결과 데이터프레임
        """
        print("\n" + "=" * 60)
        print("하드 캐리 vs 매칭 픽싱 검증")
        print("=" * 60)

        # 상관관계 분석 실행
        corr_result = self.analyze_correlation(high_ti_percentile)
        high_ti_games = corr_result['high_ti_games']

        # MII가 높은데 승리한 게임만 필터링
        high_ti_wins = high_ti_games[high_ti_games['win'] == True].copy()

        print(f"\n높은 MII + 승리 게임: {len(high_ti_wins)}개")

        # 딜량 1등 분석
        hard_carry_count = 0
        potential_fixing_count = 0

        results = []

        for idx, row in high_ti_wins.iterrows():
            player_damage = row['total_damage_to_champions']
            teammate_avg_damage = row['teammate_avg_damage']

            # 타겟 플레이어가 팀 평균보다 얼마나 더 높은지 계산
            # 간단한 추정: 플레이어가 팀 평균의 1.3배 이상이면 하드캐리로 간주
            damage_ratio = player_damage / teammate_avg_damage if teammate_avg_damage > 0 else 0

            if damage_ratio >= 1.3:  # 하드 캐리 기준
                category = "Hard Carry"
                hard_carry_count += 1
            else:
                category = "Potential Match Fixing"
                potential_fixing_count += 1

            results.append({
                'match_id': row['match_id'],
                'champion': row['champion'],
                'troll_index': row['troll_index'],
                'player_damage': player_damage,
                'teammate_avg_damage': teammate_avg_damage,
                'damage_ratio': damage_ratio,
                'player_kda': row['kda'],
                'teammate_avg_kda': row['teammate_avg_kda'],
                'category': category
            })

        results_df = pd.DataFrame(results)

        print(f"\n분석 결과:")
        print(f"  하드 캐리 (본인이 딜량 1등): {hard_carry_count}게임 ({hard_carry_count/len(high_ti_wins)*100:.1f}%)")
        print(f"  매칭 픽싱 의심 (다른 플레이어가 캐리): {potential_fixing_count}게임 ({potential_fixing_count/len(high_ti_wins)*100:.1f}%)")

        print(f"\n해석:")
        if potential_fixing_count > hard_carry_count:
            print("  ⚠️  매칭 픽싱 의심 게임이 더 많습니다!")
            print("  시스템이 고승률 플레이어를 매칭해준 가능성이 있습니다.")
        else:
            print("  ✓ 대부분 본인의 하드캐리로 승리한 게임입니다.")
            print("  매칭 픽싱 증거가 약합니다.")

        return results_df

    def visualize_analysis(self, save_path: str = None):
        """
        분석 결과 시각화

        Args:
            save_path: 그래프 저장 경로 (None이면 화면에만 표시)
        """
        if self.analyzed_df is None:
            raise ValueError("먼저 calculate_troll_index()를 실행해주세요.")

        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle('매칭 픽싱 분석 대시보드', fontsize=16, fontweight='bold')

        # 1. MII 분포
        ax1 = axes[0, 0]
        self.analyzed_df['troll_index'].hist(bins=30, ax=ax1, color='skyblue', edgecolor='black')
        ax1.axvline(self.analyzed_df['troll_index'].mean(), color='red', linestyle='--',
                   label=f'평균: {self.analyzed_df["troll_index"].mean():.2f}')
        ax1.set_xlabel('매칭 무결성 지수 (MII)')
        ax1.set_ylabel('게임 수')
        ax1.set_title('MII 분포')
        ax1.legend()
        ax1.grid(alpha=0.3)

        # 2. MII vs 승률
        ax2 = axes[0, 1]
        # MII를 10개 구간으로 나누어 각 구간의 승률 계산
        self.analyzed_df['ti_bin'] = pd.cut(self.analyzed_df['troll_index'], bins=10)
        win_rate_by_ti = self.analyzed_df.groupby('ti_bin', observed=True)['win'].mean() * 100

        win_rate_by_ti.plot(kind='bar', ax=ax2, color='coral', edgecolor='black')
        ax2.set_xlabel('MII 구간')
        ax2.set_ylabel('승률 (%)')
        ax2.set_title('MII 구간별 승률')
        ax2.axhline(50, color='red', linestyle='--', label='50% 기준선')
        ax2.legend()
        ax2.grid(axis='y', alpha=0.3)
        plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45, ha='right')

        # 3. 승패별 MII 비교
        ax3 = axes[1, 0]
        win_data = self.analyzed_df[self.analyzed_df['win'] == True]['troll_index']
        loss_data = self.analyzed_df[self.analyzed_df['win'] == False]['troll_index']

        ax3.boxplot([win_data, loss_data], labels=['승리', '패배'])
        ax3.set_ylabel('매칭 무결성 지수 (MII)')
        ax3.set_title('승패별 MII 분포')
        ax3.grid(axis='y', alpha=0.3)

        # 통계 추가
        ax3.text(0.5, 0.95, f'승리 평균: {win_data.mean():.2f}',
                transform=ax3.transAxes, verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.5))
        ax3.text(0.5, 0.85, f'패배 평균: {loss_data.mean():.2f}',
                transform=ax3.transAxes, verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='lightcoral', alpha=0.5))

        # 4. 본인 KDA vs 아군 평균 KDA
        ax4 = axes[1, 1]
        colors = ['green' if w else 'red' for w in self.analyzed_df['win']]
        ax4.scatter(self.analyzed_df['kda'], self.analyzed_df['teammate_avg_kda'],
                   c=colors, alpha=0.6, edgecolors='black', linewidth=0.5)
        ax4.plot([0, self.analyzed_df['kda'].max()], [0, self.analyzed_df['kda'].max()],
                'k--', label='동등선')
        ax4.set_xlabel('본인 KDA')
        ax4.set_ylabel('아군 평균 KDA')
        ax4.set_title('본인 vs 아군 KDA 비교')
        ax4.legend(['동등선', '승리', '패배'])
        ax4.grid(alpha=0.3)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"\n그래프가 저장되었습니다: {save_path}")

        plt.show()

    def generate_report(self) -> str:
        """
        종합 분석 리포트 생성

        Returns:
            리포트 문자열
        """
        if self.analyzed_df is None:
            raise ValueError("먼저 calculate_troll_index()를 실행해주세요.")

        # 기본 통계
        total_games = len(self.analyzed_df)
        wins = self.analyzed_df['win'].sum()
        losses = total_games - wins
        overall_wr = wins / total_games * 100

        # MII 통계
        avg_ti = self.analyzed_df['troll_index'].mean()

        # 상위 20% MII 게임 분석
        ti_80 = self.analyzed_df['troll_index'].quantile(0.8)
        high_ti_games = self.analyzed_df[self.analyzed_df['troll_index'] >= ti_80]
        high_ti_wr = (high_ti_games['win'].sum() / len(high_ti_games) * 100) if len(high_ti_games) > 0 else 0

        report = f"""
╔══════════════════════════════════════════════════════════════╗
║           매칭 픽싱 분석 리포트 (Match Fixing Analysis)        ║
╚══════════════════════════════════════════════════════════════╝

📊 기본 통계
  • 총 게임 수: {total_games}게임
  • 승리: {wins}게임 ({overall_wr:.1f}%)
  • 패배: {losses}게임 ({100-overall_wr:.1f}%)

📈 매칭 무결성 지수 (MII) 분석
  • 평균 MII: {avg_ti:.2f}
  • 상위 20% 기준점: {ti_80:.2f}

🎯 높은 MII 게임 (상위 20%)
  • 게임 수: {len(high_ti_games)}게임
  • 승률: {high_ti_wr:.1f}%
  • 전체 승률 대비: {high_ti_wr - overall_wr:+.1f}%p

💡 결론
"""

        if high_ti_wr < 20:
            report += "  🚨 구조적 패배 구간 (Loser's Queue) 강력히 의심됨!\n"
            report += f"  → MII가 높은 판에서 승률이 {high_ti_wr:.1f}%에 불과합니다.\n"
            report += "  → MII가 높은 판에서 플레이어의 캐리력이 무력화됨.\n"
            report += "  → 매칭 시스템이 팀원을 정해주는 순간 승패가 결정되는 경향이 매우 강함.\n"
            report += "  → Loser's Queue 의심도: 매우 높음 ⚠️\n"
        elif high_ti_wr < 30:
            report += "  ⚠️  높은 MII 게임에서 승률이 매우 낮습니다.\n"
            report += f"  → MII가 높은 판에서 승률이 {high_ti_wr:.1f}%입니다.\n"
            report += "  → 팀 구성에 따라 승패가 크게 좌우되는 구조.\n"
            report += "  → 구조적 패배 구간(Loser's Queue) 존재 가능성이 있습니다.\n"
            report += "  → Loser's Queue 의심도: 높음\n"
        elif high_ti_wr < 40:
            report += "  📉 높은 MII 게임에서 승률이 낮습니다.\n"
            report += f"  → MII가 높은 판에서 승률이 {high_ti_wr:.1f}%입니다.\n"
            report += "  → 팀원 운에 따라 승패가 결정되는 경향이 있습니다.\n"
            report += "  → Loser's Queue 의심도: 중간\n"
        elif high_ti_wr > overall_wr + 5:
            report += "  ⚠️  팀이 못했는데도 승률이 높습니다!\n"
            report += "  → 시스템이 강한 플레이어를 매칭해준 가능성이 있습니다.\n"
            report += "  → Winner's Queue (승리 보정 구간) 의심도: 높음\n"
        else:
            report += "  - 높은 MII 게임과 전체 게임의 승률이 비슷합니다.\n"
            report += "  → 개인 실력이 팀의 문제를 어느정도 극복할 수 있는 수준.\n"
            report += "  → 구조적 매칭 조작 증거는 약함.\n"

        return report


def main():
    """메인 실행 함수"""
    print("=" * 60)
    print("매칭 픽싱 분석 도구 (Match Fixing Analyzer)")
    print("=" * 60)

    # CSV 파일 읽기
    import os
    csv_files = [f for f in os.listdir('.') if f.endswith('_matches.csv')]

    if not csv_files:
        print("\n⚠️  CSV 파일을 찾을 수 없습니다.")
        print("먼저 lol_match_analyzer.py를 실행해서 데이터를 수집하세요.")
        return

    print(f"\n발견된 CSV 파일:")
    for i, file in enumerate(csv_files, 1):
        print(f"  {i}. {file}")

    if len(csv_files) == 1:
        csv_file = csv_files[0]
        print(f"\n'{csv_file}' 파일을 자동으로 선택했습니다.")
    else:
        choice = int(input("\n분석할 파일 번호를 선택하세요: ")) - 1
        csv_file = csv_files[choice]

    # 데이터 로드
    print(f"\n데이터 로딩 중: {csv_file}")
    df = pd.read_csv(csv_file)
    print(f"✓ {len(df)}개의 게임 데이터를 불러왔습니다.\n")

    # 분석 시작
    analyzer = MatchFixingAnalyzer(df)

    # 1. MII 계산
    analyzed_df = analyzer.calculate_troll_index(
        death_weight=3.0,
        kda_weight=2.0,
        damage_weight=1.5
    )

    # 2. 하드 캐리 vs 매칭 픽싱 검증
    results_df = analyzer.detect_hard_carry_vs_match_fixing(high_ti_percentile=80)

    # 3. 종합 리포트 출력
    print("\n" + analyzer.generate_report())

    # 4. 결과 저장
    output_file = csv_file.replace('_matches.csv', '_analysis.csv')
    analyzed_df.to_csv(output_file, index=False, encoding='utf-8-sig')
    print(f"\n분석 결과가 저장되었습니다: {output_file}")

    detail_file = csv_file.replace('_matches.csv', '_detailed_analysis.csv')
    results_df.to_csv(detail_file, index=False, encoding='utf-8-sig')
    print(f"상세 분석 결과가 저장되었습니다: {detail_file}")

    # 5. 시각화
    visualize = input("\n그래프를 생성하시겠습니까? (y/n): ")
    if visualize.lower() == 'y':
        graph_file = csv_file.replace('_matches.csv', '_analysis_graph.png')
        analyzer.visualize_analysis(save_path=graph_file)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n프로그램이 사용자에 의해 중단되었습니다.")
    except Exception as e:
        print(f"\n예상치 못한 오류가 발생했습니다: {e}")
        import traceback
        traceback.print_exc()
