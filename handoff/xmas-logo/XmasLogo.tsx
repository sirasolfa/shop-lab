'use client';

import { useEffect, useState, type CSSProperties, type ReactNode } from 'react';
import styles from './XmasLogo.module.css';

const SEEN_KEY = 'novera:xmas-logo-seen';

/** 눈송이: [가로 위치 %, 지름 px, 낙하 주기 s, 시작 오프셋 s, 좌우 흔들림 px] */
const FLAKES = [
  [3, 3, 6.2, 0.8, 5], [10, 4, 7.4, 4.1, -6], [17, 2, 5.6, 2.6, 4],
  [24, 3, 6.8, 5.7, -5], [31, 5, 8.2, 1.7, 6], [38, 2, 5.9, 3.9, -4],
  [45, 3, 7.1, 0.3, 5], [52, 4, 7.8, 5.2, -6], [59, 2, 6.0, 1.9, 4],
  [66, 3, 6.6, 3.3, -5], [73, 4, 8.0, 6.4, 6], [81, 2, 5.8, 0.9, -4],
  [90, 3, 7.2, 4.6, 5],
] as const;

type Props = {
  /** 기존 로고 이미지. 그대로 렌더링하고 장식만 겹친다. */
  children: ReactNode;
  /** 노출 종료 시각(이 시각부터 숨김). 시간대를 포함한 ISO 문자열 */
  until: string;
  /** 노출 시작 시각. 생략하면 바로 노출 */
  from?: string;
  /** 배포 없이 끄기 위한 플래그. false 면 기존 로고만 보인다 */
  enabled?: boolean;
};

/** drop: 모자가 떨어지며 등장 / still: 이미 본 세션이라 얹힌 상태로 시작 */
type Mode = 'off' | 'drop' | 'still';

function resolveMode(until: string, from: string | undefined, enabled: boolean): Mode {
  const now = Date.now();
  // 날짜 형식이 잘못되면 NaN 비교가 되어 장식을 숨긴다
  const active = enabled && now < Date.parse(until) && (!from || now >= Date.parse(from));
  if (!active) return 'off';
  try {
    return sessionStorage.getItem(SEEN_KEY) ? 'still' : 'drop';
  } catch {
    return 'drop';
  }
}

function markSeen() {
  try {
    sessionStorage.setItem(SEEN_KEY, '1');
  } catch {
    // 저장소를 못 쓰는 환경에서는 등장 모션이 다시 나올 뿐이라 무시한다
  }
}

export function XmasLogo({ children, until, from, enabled = true }: Props) {
  // 서버와 첫 렌더는 항상 기존 로고. 마운트 후에 장식을 붙여 hydration 불일치를 막는다.
  const [mode, setMode] = useState<Mode>('off');

  useEffect(() => {
    setMode(resolveMode(until, from, enabled));
  }, [until, from, enabled]);

  return (
    <span className={`${styles.root} ${mode === 'drop' ? styles.drop : ''}`}>
      {children}
      {mode !== 'off' && (
        <>
          <span className={styles.snow} aria-hidden="true">
            {FLAKES.map(([x, size, duration, offset, sway]) => (
              <i
                key={x}
                style={
                  {
                    left: `${x}%`,
                    width: size,
                    height: size,
                    '--t': `${duration}s`,
                    '--o': `-${offset}s`,
                    '--sway': `${sway}px`,
                    '--rest': (offset / duration).toFixed(2),
                  } as CSSProperties
                }
              />
            ))}
          </span>
          <svg
            className={styles.art}
            viewBox="0 0 200 25"
            fill="none"
            aria-hidden="true"
            focusable="false"
            onAnimationEnd={markSeen}
          >
            <g className={styles.hat}>
              <g transform="translate(-8.4 -9.8) scale(.02392)">
                <path d="M118 190C190 110 330 30 510 8C560 2 590 22 625 66C710 100 800 170 832 262C836 370 800 480 768 574C752 632 690 628 680 580L692 440Z" fill="#E3202B"/>
                <path d="M118 190C190 110 330 30 510 8C420 48 260 100 168 212Z" fill="#F4474B"/>
                <path d="M330 118C450 128 530 200 600 384L520 346C490 240 430 160 330 118Z" fill="#C0121F"/>
                <path d="M516 72C560 190 610 262 668 300C720 304 770 290 786 268C740 262 700 290 690 440L640 420C600 330 550 200 516 72Z" fill="#A50D19"/>
                <path d="M786 268C742 272 706 330 692 440L680 580C684 600 694 612 708 616C700 520 730 380 786 268Z" fill="#C0121F"/>
                <path d="M98 182C109 168 155 183 156 201C167 187 213 202 214 220C225 206 271 223 271 241C283 228 328 247 327 265C339 251 384 270 383 289C396 276 440 296 438 314C451 301 495 322 493 340C506 327 550 348 548 366C562 354 605 377 602 395C615 383 658 407 655 424C672 419 701 457 691 472C707 481 698 526 680 529C692 543 668 585 650 582C656 599 621 628 606 619C595 633 549 618 549 600C536 612 492 591 494 573C481 585 438 564 440 546C427 558 383 536 385 518C372 531 329 509 331 491C318 503 274 482 276 464C264 477 220 456 221 438C209 451 164 430 166 412C154 426 109 409 109 391C98 405 52 387 53 369C36 375 7 338 17 323C2 313 14 266 32 265C17 255 30 208 48 207C45 189 86 169 98 182Z" fill="#fff" stroke="#AEBFDD" strokeWidth="16" strokeLinejoin="round"/>
                <path d="M39 314C162 341 420 448 594 537C591 545 584 553 572 557C568 558 566 558 565 557C563 556 560 556 558 557C555 560 553 561 549 561C538 561 528 558 521 552C518 549 517 547 517 546C517 543 515 541 512 540C510 538 507 539 505 541C504 542 502 542 497 542C488 541 476 536 470 529C467 526 467 523 467 522C467 519 466 517 463 515C460 514 457 514 455 516C454 517 452 518 447 518C438 516 427 511 421 505C418 501 418 499 418 498C418 495 417 492 414 491C411 489 408 490 406 492C405 492 403 493 398 493C389 491 377 486 371 479C368 476 368 474 368 473C368 469 367 466 364 465C361 464 358 464 355 467C355 467 353 468 348 468C339 467 328 462 322 455C319 451 319 449 319 448C319 445 317 442 315 441C312 439 309 440 307 442C306 443 304 443 299 443C289 442 278 437 272 430C269 427 269 424 269 423C269 420 267 417 265 416C262 415 258 415 256 418C256 418 254 419 250 419C240 418 229 413 223 406C219 403 219 401 219 399C219 396 217 394 214 392C212 391 208 392 206 394C206 395 204 396 199 395C190 394 179 389 172 383C169 379 169 377 169 376C169 373 167 370 164 369C162 367 158 368 156 371C155 372 153 373 149 373C139 373 128 369 121 363C118 360 117 357 117 356C117 353 115 350 112 349C109 348 106 349 104 352C104 352 102 354 98 354C88 353 77 349 70 343C67 340 66 338 66 337C66 334 65 332 63 331C61 329 59 329 57 329C52 330 44 325 38 317Z" fill="#D6E0F1"/>
                <path d="M789 700C802 709 790 749 774 749C780 764 749 791 735 783C732 799 691 804 684 790C673 802 636 785 637 769C622 773 599 738 609 726C594 721 594 679 609 674C599 662 622 627 637 631C636 615 673 598 684 610C691 596 732 601 735 617C749 609 780 636 774 651C790 651 802 691 789 700Z" fill="#fff" stroke="#AEBFDD" strokeWidth="16" strokeLinejoin="round"/>
                <path d="M612 716C640 776 730 800 782 730C776 800 640 830 612 716Z" fill="#D6E0F1"/>
              </g>
            </g>
          </svg>
        </>
      )}
    </span>
  );
}
