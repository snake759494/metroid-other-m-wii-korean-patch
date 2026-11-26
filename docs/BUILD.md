# 재빌드

## 준비물

- Python 3.11 이상, `pip install pillow`
- Git for Windows의 bash
- Dolphin의 `DolphinTool.exe`, [Wiimms ISO Tools](https://wit.wiimm.de/)의 `wit.exe` (`tools/wit/`에 둡니다)
- 원본 일본판 R3OJ01 디스크(RVZ 또는 ISO). ISO로 바꿨을 때 MD5가 README 표의 값이어야 합니다.
- 글꼴(`docs/FONT_CREDITS.md`)을 저장소 최상위에 둡니다.
- (배포 파일을 만들 때) xdelta3

## 순서

```bash
mkdir -p work/text && cp text/* work/text/
DolphinTool.exe convert -i 'Metroid - Other M (Japan) (En,Ja).rvz' -o work/original.iso -f iso
# 원본 파일 중 바꿀 대상만 work/orig 로 추출
tools/wit/wit.exe extract work/original.iso work/orig --psel data --files +/message/ --files +/font/ --files +/rel/ -q
bash tools/rebuild.sh   # work/patched.iso
```

`rebuild.sh`는 다음을 차례로 합니다.
1. `build.py`: 문장 교체, 실행 파일 메시지, 글꼴 생성(`mkfont.py`) → `work/patch`
2. `mkimg.py`: UI 아카이브의 그림 글자를 다시 그림(필요할 때만 디스크 일부를 `work/num`에 추출하고 끝나면 지움)
3. `patchiso.py`: 복호화 이미지에 바뀐 파일을 원래 자리에 쓰고, 바뀐 해시 그룹만 다시 계산
4. 다시 암호화하고 TMD를 고친 뒤 `wit verify`

`wit verify`에서 `+OK`가 나와야 합니다.

스트랩 주의 화면(`layout/strap`)은 닌텐도 한국어판 게임의 이미지를 썼기 때문에 저장소에 넣지 않았습니다. 이 파일 없이 빌드하면 스트랩 화면만 일본어로 남습니다.

## 배포 파일 만들기

```bash
xdelta3 -e -0 -B 2147483648 -s work/original.iso work/patched.iso Metroid_OtherM_Wii_KO_v1.3.xdelta
```

결과 ISO의 SHA-1이 README 표의 값과 같으면 배포판과 같은 결과입니다.
