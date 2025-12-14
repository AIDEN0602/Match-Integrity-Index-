import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
import warnings
warnings.filterwarnings('ignore')

class OutlierAnalyzer:
    """Proxies vs Ground Truth 괴리 분석 클래스"""

    def __init__(self, df: pd.DataFrame):
        """
        Args:
            df: lol_match_analyzer.py에서 생성된 데이터프레임
        """
        self.df = df.copy()
        self.troll_wins_df = None

    def filter_win_games(self) -> pd.DataFrame:
        """
        승리 게임만 필터링

        Returns:
            승리 게임 데이터프레임
        """
        win_games = self.df[self.df['win'] == True].copy()
        print("=" * 60)
        print("1단계: 승리 게임 필터링 (Ground Truth Check)")
        print("=" * 60)
        print(f"총 게임 수: {len(self.df)}게임")
        print(f"승리 게임: {len(win_games)}게임 ({len(win_games)/len(self.df)*100:.1f}%)")
        return win_games

    def detect_high_death_trolls(self, death_threshold: int = 10) -> pd.DataFrame:
        """
        고데스(10데스 이상) 트롤이 있는 승리 게임 탐지

        Args:
            death_threshold: 트롤로 간주할 데스 기준 (기본: 10)

        Returns:
            트롤이 포함된 승리 게임 데이터프레임
        """
        print("\n" + "=" * 60)
        print(f"2단계: 고데스({death_threshold}+ deaths) 트롤 탐지 (Proxy Check)")
        print("=" * 60)

        win_games = self.filter_win_games()

        # 고데스 트롤이 있는 게임 필터링
        # teammate_avg_deaths가 높거나, 특정 팀원이 10데스 이상인 경우
        # 여기서는 간접적으로 teammate_avg_deaths를 사용하여 추정
        # 더 정확한 분석을 위해서는 개별 팀원 데이터가 필요하지만,
        # 현재 데이터에서는 평균값만 있으므로 추정 로직 사용

        troll_games = []

        for idx, row in win_games.iterrows():
            # 아군 평균 데스가 높으면 누군가 많이 죽었을 가능성
            avg_deaths = row['teammate_avg_deaths']

            # 평균이 7 이상이면 누군가 10데스 이상일 가능성이 높음
            # (4명 평균이 7이면, 한 명이 10+ 나머지가 적을 수도 있음)
            if avg_deaths >= 7.0:
                troll_games.append(row)

        self.troll_wins_df = pd.DataFrame(troll_games)

        print(f"\n고데스 트롤이 있는 승리 게임: {len(self.troll_wins_df)}게임")
        print(f"전체 승리 게임 대비: {len(self.troll_wins_df)/len(win_games)*100:.1f}%")

        if len(self.troll_wins_df) == 0:
            print("\n⚠️  고데스 트롤이 있는 승리 게임을 찾지 못했습니다.")
            print("기준을 낮춰서 다시 시도합니다...")

            # 기준을 낮춰서 재시도 (평균 6데스 이상)
            troll_games = []
            for idx, row in win_games.iterrows():
                if row['teammate_avg_deaths'] >= 6.0:
                    troll_games.append(row)

            self.troll_wins_df = pd.DataFrame(troll_games)
            print(f"완화된 기준(평균 6+ 데스)으로 찾은 게임: {len(self.troll_wins_df)}게임")

        return self.troll_wins_df

    def analyze_team_performance(self) -> pd.DataFrame:
        """
        팀 퍼포먼스 비교 분석

        Returns:
            분석 결과 데이터프레임
        """
        print("\n" + "=" * 60)
        print("3단계: 팀 퍼포먼스 비교 분석")
        print("=" * 60)

        if self.troll_wins_df is None or len(self.troll_wins_df) == 0:
            print("분석할 게임이 없습니다.")
            return pd.DataFrame()

        results = []

        for idx, row in self.troll_wins_df.iterrows():
            # 본인 vs 팀 평균 비교
            player_kda = row['kda']
            team_avg_kda = row['teammate_avg_kda']
            kda_diff = player_kda - team_avg_kda

            player_damage = row['total_damage_to_champions']
            team_avg_damage = row['teammate_avg_damage']
            damage_ratio = player_damage / team_avg_damage if team_avg_damage > 0 else 0

            # 트롤 특성 분석
            team_avg_deaths = row['teammate_avg_deaths']

            # MVP 추정 (본인이 딜량에서 팀 평균의 1.3배 이상이면 본인이 캐리)
            is_player_mvp = damage_ratio >= 1.3

            # 트롤 유형 분류
            if team_avg_kda < 2.0 and team_avg_deaths >= 7:
                troll_type = "팀 전체 붕괴 (Team Collapse)"
            elif team_avg_deaths >= 8:
                troll_type = "극단적 트롤 존재 (Extreme Troll)"
            elif team_avg_deaths >= 6.5:
                troll_type = "고데스 플레이어 존재 (High Death Player)"
            else:
                troll_type = "공격적 플레이 (Aggressive Play)"

            results.append({
                'match_id': row['match_id'],
                'champion': row['champion'],
                'player_kda': player_kda,
                'player_kills': row['kills'],
                'player_deaths': row['deaths'],
                'player_assists': row['assists'],
                'player_damage': player_damage,
                'team_avg_kda': team_avg_kda,
                'team_avg_deaths': team_avg_deaths,
                'team_avg_damage': team_avg_damage,
                'kda_diff': kda_diff,
                'damage_ratio': damage_ratio,
                'is_player_mvp': is_player_mvp,
                'troll_type': troll_type,
                'game_duration': row['game_duration_minutes']
            })

        results_df = pd.DataFrame(results)

        # 통계 출력
        print(f"\n분석 완료: {len(results_df)}게임")
        print(f"\n본인이 MVP(캐리)한 게임: {results_df['is_player_mvp'].sum()}게임 ({results_df['is_player_mvp'].sum()/len(results_df)*100:.1f}%)")
        print(f"다른 플레이어가 캐리한 게임: {(~results_df['is_player_mvp']).sum()}게임 ({(~results_df['is_player_mvp']).sum()/len(results_df)*100:.1f}%)")

        print(f"\n트롤 유형 분포:")
        for troll_type, count in results_df['troll_type'].value_counts().items():
            print(f"  • {troll_type}: {count}게임 ({count/len(results_df)*100:.1f}%)")

        return results_df

    def generate_detailed_report(self, results_df: pd.DataFrame):
        """
        상세 리포트 생성

        Args:
            results_df: analyze_team_performance()의 결과
        """
        if results_df is None or len(results_df) == 0:
            print("리포트를 생성할 데이터가 없습니다.")
            return

        print("\n" + "=" * 60)
        print("상세 게임 리포트")
        print("=" * 60)

        # 가장 극단적인 케이스 (팀 평균 데스가 가장 높은 게임) 상위 10개
        top_troll_games = results_df.nlargest(min(10, len(results_df)), 'team_avg_deaths')

        print(f"\n가장 극단적인 케이스 (팀 평균 데스 상위 {len(top_troll_games)}개):")
        print("-" * 60)

        for i, (idx, row) in enumerate(top_troll_games.iterrows(), 1):
            print(f"\n[게임 {i}] Match ID: {row['match_id']}")
            print(f"  챔피언: {row['champion']}")
            print(f"  게임 시간: {row['game_duration']:.1f}분")
            print(f"\n  본인 성적:")
            print(f"    KDA: {row['player_kills']}/{row['player_deaths']}/{row['player_assists']} (KDA: {row['player_kda']:.2f})")
            print(f"    딜량: {row['player_damage']:,}")
            print(f"\n  아군 평균:")
            print(f"    평균 KDA: {row['team_avg_kda']:.2f}")
            print(f"    평균 데스: {row['team_avg_deaths']:.1f} ⚠️")
            print(f"    평균 딜량: {row['team_avg_damage']:,.0f}")
            print(f"\n  비교:")
            print(f"    KDA 차이: {row['kda_diff']:+.2f}")
            print(f"    딜량 비율: {row['damage_ratio']:.2f}x")
            print(f"\n  분석:")
            print(f"    트롤 유형: {row['troll_type']}")
            print(f"    MVP: {'본인' if row['is_player_mvp'] else '다른 팀원'}")

            if not row['is_player_mvp'] and row['team_avg_deaths'] >= 7:
                print(f"    💡 분석: 팀이 극단적으로 못했는데 다른 팀원이 캐리해서 승리")
                print(f"         → 매칭 픽싱 의심 케이스")
            elif row['is_player_mvp'] and row['team_avg_deaths'] >= 7:
                print(f"    💪 분석: 팀이 못했지만 본인이 하드캐리해서 승리")
                print(f"         → 개인 실력으로 트롤 극복")

            print("-" * 60)

    def generate_summary_report(self) -> str:
        """
        종합 요약 리포트 생성

        Returns:
            리포트 문자열
        """
        if self.troll_wins_df is None or len(self.troll_wins_df) == 0:
            return "분석할 데이터가 없습니다."

        total_games = len(self.df)
        win_games = len(self.df[self.df['win'] == True])
        troll_win_games = len(self.troll_wins_df)

        troll_win_rate = (troll_win_games / win_games * 100) if win_games > 0 else 0

        # 팀 평균 데스 통계
        avg_team_deaths_in_troll_wins = self.troll_wins_df['teammate_avg_deaths'].mean()
        max_team_deaths = self.troll_wins_df['teammate_avg_deaths'].max()

        report = f"""
╔══════════════════════════════════════════════════════════════╗
║     Proxies vs Ground Truth 괴리 분석 리포트                  ║
╚══════════════════════════════════════════════════════════════╝

📊 기본 통계
  • 총 게임 수: {total_games}게임
  • 승리 게임: {win_games}게임
  • 고데스 트롤 포함 승리 게임: {troll_win_games}게임

📈 괴리 분석
  • 승리 게임 중 트롤 존재 비율: {troll_win_rate:.1f}%
  • 트롤 게임의 평균 팀 데스: {avg_team_deaths_in_troll_wins:.1f}
  • 최고 팀 평균 데스: {max_team_deaths:.1f}

💡 핵심 인사이트
"""

        if troll_win_rate > 20:
            report += f"""  ⚠️  승리 게임의 {troll_win_rate:.1f}%에서 팀원 트롤이 존재했습니다!
  → Proxies(팀 평균 데스)와 Ground Truth(승리)의 괴리가 큽니다.
  → 이론상 패배해야 정상인데 승리한 케이스가 많습니다.

  가능한 해석:
  1. 본인이 매우 잘해서 트롤을 업고 이긴 경우 (하드캐리)
  2. 시스템이 다른 강한 플레이어를 매칭해준 경우 (매칭 보정)
  3. 상대 팀도 트롤이 있어서 이긴 경우 (양팀 트롤 상쇄)
"""
        elif troll_win_rate > 10:
            report += f"""  - 승리 게임의 {troll_win_rate:.1f}%에서 팀원 트롤이 존재했습니다.
  → 일부 게임에서 Proxies와 Ground Truth의 괴리가 발견됩니다.
  → 정상 범위 내이지만, 분석해볼 가치가 있습니다.
"""
        else:
            report += f"""  ✓ 승리 게임의 {troll_win_rate:.1f}%만 팀원 트롤이 존재했습니다.
  → Proxies와 Ground Truth가 대체로 일치합니다.
  → 정상적인 매칭 시스템으로 보입니다.
"""

        report += "\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

        return report


def main():
    """메인 실행 함수"""
    print("=" * 60)
    print("Proxies vs Ground Truth 괴리 분석 도구")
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
    analyzer = OutlierAnalyzer(df)

    # 1. 고데스 트롤 탐지
    troll_wins_df = analyzer.detect_high_death_trolls(death_threshold=10)

    if len(troll_wins_df) == 0:
        print("\n분석을 종료합니다.")
        return

    # 2. 팀 퍼포먼스 분석
    results_df = analyzer.analyze_team_performance()

    # 3. 상세 리포트 생성
    analyzer.generate_detailed_report(results_df)

    # 4. 종합 요약
    print("\n" + analyzer.generate_summary_report())

    # 5. 결과 저장
    output_file = csv_file.replace('_matches.csv', '_outlier_analysis.csv')
    results_df.to_csv(output_file, index=False, encoding='utf-8-sig')
    print(f"\n분석 결과가 저장되었습니다: {output_file}")

    # 추가 통계
    print("\n" + "=" * 60)
    print("추가 통계")
    print("=" * 60)

    if len(results_df) > 0:
        print(f"\n평균 KDA 차이: {results_df['kda_diff'].mean():+.2f}")
        print(f"평균 딜량 비율: {results_df['damage_ratio'].mean():.2f}x")
        print(f"\n본인 MVP 비율: {results_df['is_player_mvp'].sum()/len(results_df)*100:.1f}%")

        # 가장 극단적인 케이스
        most_extreme = results_df.loc[results_df['team_avg_deaths'].idxmax()]
        print(f"\n가장 극단적인 게임:")
        print(f"  Match ID: {most_extreme['match_id']}")
        print(f"  챔피언: {most_extreme['champion']}")
        print(f"  팀 평균 데스: {most_extreme['team_avg_deaths']:.1f}")
        print(f"  MVP: {'본인' if most_extreme['is_player_mvp'] else '다른 팀원'}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n프로그램이 사용자에 의해 중단되었습니다.")
    except Exception as e:
        print(f"\n예상치 못한 오류가 발생했습니다: {e}")
        import traceback
        traceback.print_exc()
