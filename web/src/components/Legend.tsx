import { COLORS } from "../colors";
import type { ColorMode } from "./MapView";

function Dot({ color, ring, faded, size = 10 }: { color: string; ring?: string; faded?: boolean; size?: number }) {
  return (
    <span
      className="inline-block shrink-0 rounded-full"
      style={{
        width: size,
        height: size,
        background: color,
        opacity: faded ? 0.5 : 1,
        boxShadow: ring ? `0 0 0 2px ${ring}` : undefined,
      }}
    />
  );
}

function Row({ swatch, children }: { swatch: React.ReactNode; children: React.ReactNode }) {
  return (
    <li className="flex items-center gap-2.5">
      <span className="flex w-3.5 justify-center">{swatch}</span>
      <span>{children}</span>
    </li>
  );
}

function Group({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div>
      <div className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-stone-400">{title}</div>
      <ul className="space-y-1">{children}</ul>
    </div>
  );
}

export function Legend({ mode, regional }: { mode: ColorMode; regional: boolean }) {
  return (
    <div className="space-y-3 text-[13px] text-stone-600">
      {mode === "live" ? (
        <>
          <Group title="Homes still ahead of the fire">
            <Row swatch={<Dot color={COLORS.warned} size={11} />}>Warning list: highest-risk 10%</Row>
            <Row swatch={<Dot color={COLORS.watch} />}>Watch: next 20%</Row>
            <Row swatch={<Dot color={COLORS.ahead} />}>Lower risk</Row>
          </Group>
          <Group title="Homes the fire has reached">
            <Row swatch={<Dot color={COLORS.destroyed} size={9} />}>Destroyed</Row>
            <Row swatch={<Dot color={COLORS.survived} size={9} />}>Not destroyed</Row>
            {regional && <Row swatch={<Dot color={COLORS.reached} faded size={9} />}>Not inspected</Row>}
          </Group>
        </>
      ) : (
        <Group title="Damage found afterwards">
          <Row swatch={<Dot color={COLORS.destroyed} />}>Destroyed</Row>
          <Row swatch={<Dot color={COLORS.survived} />}>Not destroyed</Row>
          {regional && <Row swatch={<Dot color={COLORS.uninspected} />}>Not inspected</Row>}
          <Row swatch={<Dot color="#ffffff" ring={COLORS.warned} />}>On the warning list at this hour</Row>
        </Group>
      )}
      <Group title="Fire seen from space">
        <Row
          swatch={<span className="h-3 w-3 rounded-[3px] border" style={{ background: "#fdba74", borderColor: COLORS.goesLine }} />}
        >
          GOES-18 fire pixel (about 2 km, every 5 min)
        </Row>
        <Row swatch={<Dot color={COLORS.viirs} size={8} />}>VIIRS hot spot (375 m); older ones fade</Row>
      </Group>
    </div>
  );
}
