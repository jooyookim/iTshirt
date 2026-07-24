# extract_python.py — ipynb에서 Python 코드만 추출

Jupyter/Colab 노트북(`.ipynb`)에서 **code 셀의 Python 코드만** 뽑아 `.py` 파일로 저장합니다.
markdown 셀, 셀 출력, 실행 결과는 모두 제외됩니다.

## 사용법

```bash
# 노트북 하나를 같은 이름의 .py 로 추출 (notebook.py 생성)
python extract_python.py notebook.ipynb

# 출력 파일 지정
python extract_python.py notebook.ipynb -o out.py

# 표준출력으로 내보내기
python extract_python.py notebook.ipynb --stdout

# 여러 파일 / 폴더 한 번에 처리 (-o 는 출력 폴더)
python extract_python.py *.ipynb -o ./scripts
python extract_python.py ./notebooks -o ./scripts
```

## 옵션

| 옵션 | 설명 |
| --- | --- |
| `-o, --output` | 출력 파일(단일 입력) 또는 출력 폴더(여러 입력) |
| `--stdout` | 파일 대신 표준출력으로 내보냄 |
| `--magic {keep,comment,strip}` | 셸(`!`)·매직(`%`) 라인 처리 방식. 기본값 `comment`(주석 처리) |
| `--no-headers` | 셀 구분 헤더 주석(`# %% [code] cell N`)을 넣지 않음 |

## 참고

- Colab/Jupyter의 `!pip install ...`, `%matplotlib inline` 같은 라인은 순수 Python이
  아니므로 기본적으로 주석 처리됩니다. 그대로 두려면 `--magic keep`, 삭제하려면
  `--magic strip` 을 사용하세요.
- 표준 라이브러리만 사용하므로 별도 설치가 필요 없습니다.
