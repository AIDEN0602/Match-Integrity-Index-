import pandas as pd
from riotwatcher import LolWatcher, ApiError
import time
from typing import Dict, List, Optional
import os
from dotenv import load_dotenv
import requests

# .env 파일 로드
env_path = os.path.expanduser("~/Desktop/claude_bot/.env")
load_dotenv(env_path)

# ===== API Key 설정 =====
API_KEY = os.getenv("RIOT_API_KEY")  # .env 파일에서 API 키 불러오기
REGION = "na1"  # 북미 서버 (na1, euw1, kr 등)
CONTINENT = "americas"  # 대륙 라우팅 (americas, europe, asia 등)

class LoLMatchAnalyzer:
    """리그 오브 레전드 매치 데이터 수집 및 분석 클래스"""

    def __init__(self, api_key: str, region: str = "na1", continent: str = "americas"):
        """
        Args:
            api_key: Riot API 키
            region: 지역 코드 (kr, na1, euw1 등)
            continent: 대륙 라우팅 (asia, americas, europe 등)
        """
        self.lol_watcher = LolWatcher(api_key)
        self.api_key = api_key
        self.region = region
        self.continent = continent

    def get_puuid(self, game_name: str, tag_line: str) -> Optional[str]:
        """
        게임 이름과 태그라인으로 PUUID 조회

        Args:
            game_name: 소환사 이름 (예: "Hide on bush")
            tag_line: 태그라인 (예: "KR1")

        Returns:
            PUUID 문자열 또는 None
        """
        try:
            # Riot Account API를 직접 호출
            url = f"https://{self.continent}.api.riotgames.com/riot/account/v1/accounts/by-riot-id/{game_name}/{tag_line}"
            headers = {"X-Riot-Token": self.api_key}
            response = requests.get(url, headers=headers)

            if response.status_code == 200:
                account = response.json()
                return account['puuid']
            elif response.status_code == 404:
                print(f"플레이어를 찾을 수 없습니다: {game_name}#{tag_line}")
            elif response.status_code == 429:
                print("API 요청 제한에 도달했습니다. 잠시 후 다시 시도해주세요.")
            else:
                print(f"API 오류 발생: {response.status_code} - {response.text}")
            return None
        except Exception as e:
            print(f"오류 발생: {e}")
            return None

    def get_ranked_matches(self, puuid: str, count: int = 20) -> List[str]:
        """
        최근 랭크 게임 매치 ID 목록 조회

        Args:
            puuid: 플레이어 PUUID
            count: 가져올 게임 수

        Returns:
            매치 ID 리스트
        """
        try:
            # 랭크 게임만 필터링 (queue=420은 솔로랭크)
            matches = self.lol_watcher.match.matchlist_by_puuid(
                self.continent,
                puuid,
                count=count,
                queue=420  # 솔로 랭크 게임
            )
            return matches
        except ApiError as e:
            print(f"매치 목록 조회 실패: {e}")
            return []

    def extract_teammate_stats(self, participants: List[Dict], target_puuid: str, target_team_id: int) -> Dict:
        """
        아군 4명의 통계 계산

        Args:
            participants: 참가자 정보 리스트
            target_puuid: 타겟 플레이어 PUUID
            target_team_id: 타겟 플레이어 팀 ID

        Returns:
            아군 통계 딕셔너리
        """
        teammates = [
            p for p in participants
            if p['teamId'] == target_team_id and p['puuid'] != target_puuid
        ]

        if not teammates:
            return {
                'teammate_avg_kills': 0,
                'teammate_avg_deaths': 0,
                'teammate_avg_assists': 0,
                'teammate_avg_kda': 0,
                'teammate_total_damage': 0,
                'teammate_avg_damage': 0,
                'teammate_names': [],
                'teammate_champions': []
            }

        total_kills = sum(t['kills'] for t in teammates)
        total_deaths = sum(t['deaths'] for t in teammates)
        total_assists = sum(t['assists'] for t in teammates)
        total_damage = sum(t['totalDamageDealtToChampions'] for t in teammates)

        # KDA 계산 (deaths가 0일 경우 처리)
        kdas = []
        for t in teammates:
            if t['deaths'] == 0:
                kda = t['kills'] + t['assists']
            else:
                kda = (t['kills'] + t['assists']) / t['deaths']
            kdas.append(kda)

        avg_kda = sum(kdas) / len(teammates)

        return {
            'teammate_avg_kills': total_kills / len(teammates),
            'teammate_avg_deaths': total_deaths / len(teammates),
            'teammate_avg_assists': total_assists / len(teammates),
            'teammate_avg_kda': avg_kda,
            'teammate_total_damage': total_damage,
            'teammate_avg_damage': total_damage / len(teammates),
            'teammate_names': [t['summonerName'] for t in teammates],
            'teammate_champions': [t['championName'] for t in teammates]
        }

    def process_match(self, match_id: str, target_puuid: str) -> Optional[Dict]:
        """
        매치 데이터 처리 및 정보 추출

        Args:
            match_id: 매치 ID
            target_puuid: 타겟 플레이어 PUUID

        Returns:
            매치 정보 딕셔너리 또는 None
        """
        try:
            # API 요청 제한 방지를 위한 딜레이
            time.sleep(1.2)

            match_data = self.lol_watcher.match.by_id(self.continent, match_id)
            info = match_data['info']

            # 타겟 플레이어 정보 찾기
            target_participant = None
            for participant in info['participants']:
                if participant['puuid'] == target_puuid:
                    target_participant = participant
                    break

            if not target_participant:
                print(f"매치 {match_id}에서 플레이어를 찾을 수 없습니다.")
                return None

            # 아군 통계 계산
            teammate_stats = self.extract_teammate_stats(
                info['participants'],
                target_puuid,
                target_participant['teamId']
            )

            # 타겟 플레이어 KDA 계산
            target_kda = (
                (target_participant['kills'] + target_participant['assists']) / target_participant['deaths']
                if target_participant['deaths'] > 0
                else target_participant['kills'] + target_participant['assists']
            )

            # 매치 정보 구성
            match_info = {
                'match_id': match_id,
                'game_duration_minutes': info['gameDuration'] / 60,
                'win': target_participant['win'],

                # 타겟 플레이어 정보
                'champion': target_participant['championName'],
                'kills': target_participant['kills'],
                'deaths': target_participant['deaths'],
                'assists': target_participant['assists'],
                'kda': target_kda,
                'total_damage_to_champions': target_participant['totalDamageDealtToChampions'],
                'gold_earned': target_participant['goldEarned'],
                'vision_score': target_participant['visionScore'],

                # 아군 통계
                'teammate_avg_kills': teammate_stats['teammate_avg_kills'],
                'teammate_avg_deaths': teammate_stats['teammate_avg_deaths'],
                'teammate_avg_assists': teammate_stats['teammate_avg_assists'],
                'teammate_avg_kda': teammate_stats['teammate_avg_kda'],
                'teammate_total_damage': teammate_stats['teammate_total_damage'],
                'teammate_avg_damage': teammate_stats['teammate_avg_damage'],

                # 아군 상세 정보 (문자열로 변환)
                'teammate_names': ', '.join(teammate_stats['teammate_names']),
                'teammate_champions': ', '.join(teammate_stats['teammate_champions'])
            }

            return match_info

        except ApiError as e:
            print(f"매치 {match_id} 처리 실패: {e}")
            return None

    def analyze_player(self, game_name: str, tag_line: str, match_count: int = 20) -> pd.DataFrame:
        """
        플레이어의 최근 랭크 게임 분석

        Args:
            game_name: 소환사 이름
            tag_line: 태그라인
            match_count: 분석할 게임 수 (기본 20게임)

        Returns:
            분석 결과 데이터프레임
        """
        print(f"플레이어 조회 중: {game_name}#{tag_line}")

        # PUUID 조회
        puuid = self.get_puuid(game_name, tag_line)
        if not puuid:
            print("플레이어를 찾을 수 없습니다.")
            return pd.DataFrame()

        print(f"PUUID: {puuid}")

        # 매치 ID 목록 조회
        print(f"최근 {match_count}개의 랭크 게임 조회 중...")
        match_ids = self.get_ranked_matches(puuid, match_count)

        if not match_ids:
            print("매치를 찾을 수 없습니다.")
            return pd.DataFrame()

        print(f"{len(match_ids)}개의 매치를 찾았습니다. 데이터 수집 중...")

        # 각 매치 데이터 수집
        matches_data = []
        for i, match_id in enumerate(match_ids, 1):
            print(f"처리 중: {i}/{len(match_ids)} - {match_id}")
            match_info = self.process_match(match_id, puuid)
            if match_info:
                matches_data.append(match_info)

        # 데이터프레임 생성
        df = pd.DataFrame(matches_data)

        print(f"\n데이터 수집 완료! 총 {len(df)}개의 게임 데이터를 수집했습니다.")
        return df


# ===== 메인 실행 코드 =====
def main():
    """메인 실행 함수"""

    # 분석기 초기화
    analyzer = LoLMatchAnalyzer(API_KEY, REGION, CONTINENT)

    # 플레이어 정보 입력
    game_name = input("소환사 이름을 입력하세요: ")
    tag_line = input("태그라인을 입력하세요 (예: NA1): ")

    # 데이터 수집
    df = analyzer.analyze_player(game_name, tag_line, match_count=100)

    if not df.empty:
        # 결과 출력
        print("\n===== 수집된 데이터 미리보기 =====")
        print(df.head())

        print("\n===== 기본 통계 =====")
        print(f"총 게임 수: {len(df)}")
        print(f"승리: {df['win'].sum()}게임 ({df['win'].sum()/len(df)*100:.1f}%)")
        print(f"평균 KDA: {df['kda'].mean():.2f}")
        print(f"평균 딜량: {df['total_damage_to_champions'].mean():.0f}")
        print(f"평균 시야 점수: {df['vision_score'].mean():.1f}")

        # CSV 저장
        filename = f"{game_name}_{tag_line}_matches.csv"
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"\n데이터가 '{filename}' 파일로 저장되었습니다.")
    else:
        print("수집된 데이터가 없습니다.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n프로그램이 사용자에 의해 중단되었습니다.")
    except Exception as e:
        print(f"\n예상치 못한 오류가 발생했습니다: {e}")
