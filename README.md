# 🌍 국제정세 긴장 지수 대시보드

GDELT Project API로 수집한 국제뉴스를 분석하여
지정학적 긴장 지수와 시장(유가·환율·코스피) 연관성을 시각화합니다.

## 데이터 소스
- **뉴스**: [GDELT Project](https://www.gdeltproject.org/) (무료, API키 불필요)
- **시장**: Yahoo Finance (yfinance)

## 추적 키워드
| 카테고리 | 키워드 |
|---|---|
| 중동_긴장 | Iran, Hormuz, Gaza, Hamas, Hezbollah |
| 무역_관세 | tariff, trade war, semiconductor, chip ban |
| 에너지 | oil price, OPEC, crude oil, LNG |
| 한반도 | North Korea, DPRK, Kim Jong Un, South Korea |

## 로컬 실행
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Streamlit Cloud 배포
1. 이 레포를 GitHub에 push
2. [share.streamlit.io](https://share.streamlit.io) 접속
3. 레포 선택 → `app.py` 지정 → Deploy
