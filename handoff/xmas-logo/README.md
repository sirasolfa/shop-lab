# 헤더 크리스마스 로고 전달 문서

`shop.novera.town` 헤더 로고에 산타 모자와 눈을 얹는 React 컴포넌트입니다.
기존 로고 이미지는 그대로 두고 장식만 겹칩니다. 추가 라이브러리와 이미지 요청은 없습니다.

- 디자인: [Figma 모바일](https://www.figma.com/design/Li8im2dMEZygQo0p7s4ea2/-NOVERA--shop?node-id=8149-117156) · [Figma PC](https://www.figma.com/design/Li8im2dMEZygQo0p7s4ea2/-NOVERA--shop?node-id=8156-117300)
- 파일: `XmasLogo.tsx`, `XmasLogo.module.css`
- 움직임 확인: `demo.html` 을 브라우저로 열기

## 적용

두 파일을 같은 폴더에 넣고, 헤더의 로고 이미지를 감쌉니다. 링크와 이미지 속성은 바꾸지 않습니다.

```tsx
import { XmasLogo } from './XmasLogo';

<a className="relative flex items-center text-2xl font-bold" aria-label="NOVERA Shop 홈으로 가기" href="/">
  <XmasLogo until="2026-12-26T00:00:00+09:00">
    <Image
      src="/logo-novera-shop.svg"
      alt="NOVERA Shop 홈으로 가기"
      width={200}
      height={24}
      className="h-[18px] w-[149px] md:h-[24px] md:w-[199px]"
    />
  </XmasLogo>
</a>
```

`until` 날짜는 예시입니다. 실제 종료일을 정해 넣어 주세요.

**`/logo-novera-shop.svg` 파일은 덮어쓰지 마세요.** 장바구니와 로그인 페이지도 같은 파일을 불러옵니다.

| prop | 필수 | 설명 |
|---|---|---|
| `until` | 예 | 종료 시각. 이 시각부터 기존 로고만 보임. `+09:00` 처럼 시간대 포함 |
| `from` | 아니요 | 시작 시각. 미리 배포해 두고 예약 노출할 때 사용 |
| `enabled` | 아니요 | 기본 `true`. 원격 플래그를 연결하면 배포 없이 끌 수 있음 |

## 동작

- 모자 등장(0.8초)은 브라우저 탭 세션마다 한 번만 나옵니다. 이후 페이지 이동에서는 얹힌 상태로 보입니다.
- PC에서 로고에 마우스를 올리면 모자가 까딱입니다. 눈은 로고 주변에서 계속 내립니다.
- 모션 줄이기 설정에서는 모자와 눈이 정지 상태로 보입니다.
- 서버와 첫 렌더에서는 기존 로고만 그리고, 마운트 후 장식을 붙입니다. 전부 absolute 라 밀림이 없습니다.
- 기간은 마운트할 때 사용자 기기 시계로 판단합니다. 이미 열려 있는 화면은 새로고침해야 바뀝니다.

## 확인한 것

운영 홈을 로컬 Chromium에서 열고, 로고 링크 안에 이 컴포넌트를 렌더링해 확인했습니다. 운영 코드에 넣어 빌드한 것은 아닙니다.

| 화면 폭 | 로고·헤더 크기와 위치 | 가로 스크롤 | 눈 영역과 검색창 간격 |
|---|---|---|---|
| 360 / 375 | 변화 없음 | 없음 | 검색창 없음 |
| 768 / 1440 | 변화 없음 | 없음 | 4px, 겹치지 않음 |

- hydration 오류 없음 (React 19 Strict Mode)
- 종료 후, 시작 전, `enabled={false}`, 잘못된 날짜: 모두 기존 로고만 표시
- 호버를 떼거나 다시 마운트해도 등장 모션이 반복되지 않음
- 용량: JS와 CSS 합쳐 압축 기준 약 3KB

## 확인이 필요한 것

- [ ] 노출 기간
- [ ] 적용 페이지. 홈과 검색은 같은 헤더 구조. 결제 화면은 제외 권장
- [ ] `enabled` 에 연결할 플래그 유무
- [ ] iPhone Safari, 삼성 인터넷 실제 기기 확인
- [ ] 페이지를 이동해도 모자가 다시 떨어지지 않는지
- [ ] 상단 띠배너를 닫았을 때와 스크롤로 헤더가 고정됐을 때의 모습
- [ ] 접근성 기준: 눈은 5초 넘게 계속 움직이고 화면에 멈춤 버튼은 없음. 사내 기준이 WCAG 2.2.2 준수라면 눈 반복 횟수를 제한해야 함

## 조정과 되돌리기

- 눈 영역은 CSS의 `--snow-*`, 눈의 양과 속도는 `FLAKES`, 모자 위치는 `.hat` 의 `--at` 에서 바꿉니다.
- 급할 때는 `enabled={false}`, 시즌이 끝나면 `<XmasLogo>` 감싼 부분과 두 파일을 지우면 됩니다.
