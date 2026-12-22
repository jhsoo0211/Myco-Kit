# MyCo-Kit

<p align="center">
  <img src="docs/assets/intro.svg" alt="MyCo-Kit 소개 애니메이션" width="100%">
</p>

**버섯 폐배지를 자원순환 STEAM 교육 키트로 전환하는 MyCo-Kit의 공식 웹사이트**

[Live Site](https://jhsoo0211.github.io/Myco-Kit/) · [Portfolio Case Study](https://app.notion.com/p/3b68a4915b168192903ec79b6aa214ff)

MyCo-Kit은 균사체 흡음재 아이디어에서 출발해 수요, 원가, 위생, 운영 조건을 검토한 뒤 **버섯 폐배지 기반 교육 키트**로 피벗한 프로젝트입니다. 이 저장소는 문제 정의, 제품 흐름, 교육 가치와 팀 활동을 설명하는 14페이지 웹 MVP를 담고 있습니다.

## My Role

`2025.09–현재` · CTO

- 제품 기획과 사업 전략, 피벗 근거 정리
- React/TypeScript 웹 MVP 구현
- 대외 프로그램·지원서 문서화
- 콘텐츠, 촬영, 안전 Q&A 구조 설계

## What the Site Covers

- 문제와 자원순환 구조
- 키트 사용·관찰·성형 과정
- 교육 프로그램과 기대 학습 결과
- 팀 소개, FAQ, 문의 흐름
- 모바일·데스크톱 반응형 UI와 모션

## Tech

| Area | Stack |
|---|---|
| Frontend | React 19, TypeScript 6, Vite 8 |
| Styling | Tailwind CSS 4 |
| Motion | Framer Motion, GSAP |
| UI | Radix UI, Lucide React |

## Run Locally

```bash
npm install
npm run dev
```

프로덕션 빌드:

```bash
npm run build
npm run preview
```

`main`에 병합하면 GitHub Actions가 [GitHub Pages](https://jhsoo0211.github.io/Myco-Kit/)에 올립니다. 하위 경로에서 열리므로 `public/` 파일은 `asset('/images/…')`로 부르세요.

## Evidence and Boundaries

확인된 범위:

- 배양·성형에 대한 내부 관찰과 제품 콘셉트 문서
- U300 성장트랙, The Waffle 4, 건국대 창업동아리, 하나 소셜벤처 활동
- 현재 공개된 React/TypeScript 웹 MVP

아직 검증하지 않은 범위:

- 파일럿 전환율, 계약, 매출
- 외부 안전 인증이나 표준화된 교육 효과
- 일부 문의·결제·외부 미디어 연결에 필요한 운영 설정

아이디어의 가능성과 실제 운영 성과를 섞어 쓰지 않았습니다.

## Documentation

- [Site documentation](docs/SITE_DOCUMENTATION.md)
- [Text-only documentation](docs/SITE_DOCUMENTATION_TEXT.md)
- [Page screenshots](docs/screenshots/)

## Project Status

웹 MVP는 공개되어 있으며, 제품·운영 검증은 진행 중입니다.
