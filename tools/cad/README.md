# 몰드 파일 만들기

치수는 `molds.json` 한 곳에만 있고, 여기서 STL·STEP·DXF·미리보기 그림이 모두 나옵니다.

```bash
# 1) STL과 미리보기 그림 (Blender 5.3)
blender -b --python-exit-code 1 --python tools/cad/build_molds.py -- /tmp/mold public/images/molds
# 2) STEP·DXF (Python 3.12, pip install cadquery==2.8.0)
python tools/cad/build_step.py /tmp/mold
# 3) zip으로 묶고 확인
python3 tools/cad/pack.py /tmp/mold
python tools/cad/check_files.py --step
```

- `size_mm`은 완성품(몰드 안쪽 윗면) 크기입니다. 바깥은 벽 2 mm와 테두리만큼 큽니다.
- 벽은 2도 기울어 있고(완성품을 빼기 쉽게), 테두리 아래는 45도라 서포트 없이 출력하도록 설계했습니다.
- `check_files.py`는 CI에서도 돕니다. 페이지의 다운로드 목록, zip 구성, STL의 닫힘·치수를 봅니다.
- 아직 실물로 출력하거나 균사체를 채워 보지 않았습니다.
