# CaravanShare (카라반 공유 플랫폼)

## 프로젝트 소개
CaravanShare는 사용자들이 카라반을 예약하고 공유할 수 있는 플랫폼입니다.
안정적인 예약 시스템과 사용자 친화적인 인터페이스를 제공하여,
모두에게 즐거운 여행 경험을 선사하는 것을 목표로 합니다.

## 주요 기능
- **카라반 예약:** 사용자가 원하는 날짜에 카라반을 예약할 수 있습니다.
- **예약 중복 방지:** 동일한 카라반에 대한 날짜 중복 예약을 시스템적으로 방지합니다.
- **간편한 결제 시스템:** 사용자의 잔액을 기반으로 예약 비용을 결제하고 관리합니다.

## 폴더 구조
```
caravan_share/
├── src/                          # 소스 코드
│   ├── exceptions/               # 커스텀 예외 정의
│   ├── models/                   # 데이터 모델 (User, Caravan, Reservation) 정의
│   ├── repositories/             # 데이터 저장 및 조회 로직 (현재 In-memory)
│   ├── services/                 # 비즈니스 로직 (예: 예약 서비스)
│   └── web/                      # 웹 관련 파일
│       ├── static/               # 정적 파일 (CSS, JS, 이미지 등)
│       │   ├── css/              # CSS 스타일 시트
│       │   ├── images/           # 이미지 파일
│       │   └── js/               # JavaScript 파일
│       └── templates/            # HTML 템플릿 파일
└── tests/                        # 테스트 코드
    └── test_booking_service.py   # 예약 서비스 관련 테스트
```

## 사용법

### 1. 환경 설정
Python 3.x 버전이 설치되어 있어야 합니다.

### 2. 의존성 설치
프로젝트 루트에서 다음 명령어를 실행하여 필요한 라이브러리를 설치합니다.
```bash
pip install -r caravan_share/requirements.txt
```

### 3. 테스트 실행 방법
프로젝트의 비즈니스 로직이 올바르게 작동하는지 확인하기 위해 테스트 코드를 실행할 수 있습니다.
```bash
# 프로젝트 루트 디렉토리에서 실행
pytest caravan_share/tests/
```
또는 특정 테스트 파일만 실행하려면:
```bash
# 프로젝트 루트 디렉토리에서 실행
pytest caravan_share/tests/test_booking_service.py
```

## 기여
기여를 환영합니다! 버그 보고, 기능 제안 등 언제든지 환영합니다.

## 라이선스
[TODO: 라이선스 정보를 여기에 추가하세요]
