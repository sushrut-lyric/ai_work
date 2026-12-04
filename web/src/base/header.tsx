// The Lyric header and the thin header under it, as in the design. Light theme only.
import { SegmentedControl } from "@mantine/core";
import type { ReactNode } from "react";

import { I } from "./icons";

const LOGO = (
  <svg width="731" height="240" viewBox="0 0 731 240" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M351.387 183.158H242.83V23.8502H270.14V158.579H351.387V183.158ZM368.852 228.675H347.004V205.916H368.852C378.866 205.916 384.327 202.275 386.604 195.903L391.383 183.158H386.376L338.584 62.5393H367.486L402.079 154.028L435.989 62.5393H463.982L411.41 203.868C405.265 220.026 392.52 228.675 368.852 228.675ZM500.656 183.158H473.801V62.5393H495.422L498.608 86.208C506.345 69.8217 520.456 61.1738 540.483 61.1738H545.035V87.3455H540.483C515.449 87.3455 500.656 100.773 500.656 123.531V183.158ZM569.301 46.3809C559.514 46.3809 552.004 38.6431 552.004 28.8571C552.004 19.071 559.514 11.5608 569.301 11.5608C579.314 11.5608 586.597 19.071 586.597 28.8571C586.597 38.6431 579.314 46.3809 569.301 46.3809ZM582.728 183.158H555.873V62.5393H582.728V183.158ZM659.259 186.572C619.888 186.572 596.902 158.351 596.902 121.938C596.902 82.3389 623.529 58.8979 658.577 58.8979C691.577 58.8979 713.878 79.1526 716.158 109.194H689.758C687.25 92.58 675.421 81.8836 658.349 81.8836C637.867 81.8836 624.212 97.3592 624.212 121.938C624.212 148.338 639.232 163.586 659.259 163.586C675.648 163.586 687.023 153.117 689.758 135.821H716.158C712.968 167 691.349 186.572 659.259 186.572Z" fill="black"/><mask id="mask0_7743_2591" style={{maskType:"luminance"}} maskUnits="userSpaceOnUse" x="2" y="12" width="192" height="168"><path d="M193.407 12.8135H2V179.086H193.407V12.8135Z" fill="white"/></mask><g mask="url(#mask0_7743_2591)"><path d="M193.405 51.4816C193.405 62.1734 189.074 71.8402 182.075 78.8198C179.33 81.5653 176.178 83.9046 172.698 85.7223C168.213 69.3272 153.228 57.2819 135.403 57.2819H59.9997C53.5228 57.2819 47.3939 58.8866 42.0384 61.7094C41.149 58.4612 40.6656 55.0197 40.6656 51.4816C40.6656 30.1175 57.9697 12.8135 79.3336 12.8135H154.737C176.101 12.8135 193.405 30.1175 193.405 51.4816Z" fill="black"/><path d="M174.075 95.9489C174.075 106.641 169.744 116.308 162.745 123.287C160 126.033 156.849 128.372 153.368 130.19C148.883 113.794 133.899 101.749 116.073 101.749H40.67C34.1931 101.749 28.0642 103.354 22.7087 106.177C21.8193 102.928 21.3359 99.487 21.3359 95.9489C21.3359 81.0815 29.727 68.1663 42.0428 61.7085C46.5282 78.1036 61.5121 90.1491 79.3381 90.1491H154.741C161.218 90.1491 167.347 88.5442 172.703 85.7211C173.592 88.9693 174.075 92.4108 174.075 95.9489Z" fill="black"/><path d="M154.739 140.416C154.739 151.107 150.408 160.774 143.409 167.754C136.41 174.753 126.743 179.084 116.071 179.084H40.6681C19.304 179.084 2 161.78 2 140.416C2 125.548 10.391 112.633 22.7068 106.175C27.1923 122.571 42.1762 134.615 60.0022 134.615H135.405C141.882 134.615 148.011 133.011 153.366 130.188C154.256 133.436 154.739 136.878 154.739 140.416Z" fill="black"/></g></svg>
);
const SWITCHER = (
  <svg viewBox="0 0 22 26" fill="none" xmlns="http://www.w3.org/2000/svg" style={{width:20,height:20}}>
    {[5,11,17].flatMap(x => [5.5,11.5,17.5].map(y => <circle key={`${x}${y}`} cx={x} cy={y} r="2" fill="#4D4D4D"/>))}
  </svg>
);

export function LyricHeader({ title }: { title: string }) {
  return (
    <header className="lyric-header">
      <button className="header-menu-btn">{SWITCHER}</button>
      <div className="header-logo">{LOGO}</div>
      <div className="header-divider" />
      <h4 className="header-title">{title}</h4>
      <div className="header-right">
        <button className="header-workspace-btn">
          <div className="workspace-avatar">PO</div>
          <span className="workspace-label">POC</span>
          <I n="chevron" s={12} />
        </button>
        <div className="header-divider header-divider--tight" />
        <button className="header-icon-btn"><I n="settings" s={18} /></button>
        <button className="header-icon-btn"><I n="help" s={18} /></button>
        <div className="header-divider header-divider--tight" />
        <div className="header-profile" role="button">
          <div className="user-avatar">SU</div>
          <I n="chevron" s={12} />
        </div>
      </div>
    </header>
  );
}

type SecondaryProps = {
  workflowName: string;
  pageName: string;
  rightSection?: ReactNode;
  views?: { value: string; label: string }[];
  view?: string;
  onView?: (value: string) => void;
};

export function LyricSecondaryHeader({ workflowName, pageName, rightSection, views, view, onView }: SecondaryProps) {
  const IconWorkflow = () => (<svg viewBox="0 0 14 14" fill="none" style={{width:14,height:14,flexShrink:0}} stroke="currentColor" strokeWidth="1"><path d="M5.25 7L8.75 4.083M5.25 7L8.75 9.917M5.25 7V5.833H2.917V8.167H5.25V7ZM8.75 2.917H11.083V5.25H8.75V2.917ZM8.75 8.75H11.083V11.083H8.75V8.75Z"/></svg>);
  const IconBolt = () => (<svg viewBox="0 0 24 24" fill="none" style={{width:16,height:16,flexShrink:0}}><path d="M20 9.568H13.105L14.21 2L4 14.432H10.895L9.79 22L20 9.568Z" fill="currentColor"/></svg>);
  return (
    <div className="lyric-secondary-header">
      <div className="sec-header-left">
        <div className="sec-breadcrumb">
          <div className="sec-bc-parent">
            <IconWorkflow />
            <span className="sec-bc-parent-label">{workflowName}</span>
          </div>
          <span className="sec-bc-sep">/</span>
          <div className="sec-bc-current">
            <IconBolt />
            <span>{pageName}</span>
          </div>
        </div>
      </div>
      {views && onView && (
        <div className="sec-header-center">
          <SegmentedControl value={view} onChange={onView} size="xs" data={views} />
        </div>
      )}
      <div className="sec-header-right">{rightSection}</div>
    </div>
  );
}
