import { COLORS } from "../colors";

function Dot({ color, ring, faded }: { color: string; ring?: string; faded?: boolean }) {
  return (
    <span
      className="inline-block h-2.5 w-2.5 shrink-0 rounded-full"
      style={{ background: color, opacity: faded ? 0.45 : 1, boxShadow: ring ? `0 0 0 2px ${ring}` : undefined }}
    />
  );
}

function Row({ swatch, children }: { swatch: React.ReactNode; children: React.ReactNode }) {
  return (
    <li className="flex items-center gap-2.5">
      <span className="flex w-3 justify-center">{swatch}</span>
      <span>{children}</span>
    </li>
  );
}

export function Legend({ hindsight, regional }: { hindsight: boolean; regional: boolean }) {
  return (
    <ul className="space-y-1.5 text-[13px] text-stone-600">
      {hindsight ? (
        <>
          <Row swatch={<Dot color={COLORS.destroyed} />}>Destroyed</Row>
          <Row swatch={<Dot color={COLORS.survived} />}>Not destroyed</Row>
          {regional && <Row swatch={<Dot color={COLORS.uninspected} />}>Not inspected</Row>}
          <Row swatch={<Dot color="#ffffff" ring={COLORS.warned} />}>On the warning list now</Row>
        </>
      ) : (
        <>
          <Row swatch={<Dot color={COLORS.warned} />}>On the warning list (top 10%)</Row>
          <Row swatch={<Dot color={COLORS.ahead} />}>Other homes still ahead of the fire</Row>
          <Row swatch={<Dot color={COLORS.reached} faded />}>Already reached by the fire</Row>
        </>
      )}
      <Row swatch={<span className="h-3 w-3 rounded-[3px] border" style={{ background: "#fdba74", borderColor: COLORS.goesLine }} />}>
        Fire seen from space (GOES, 2 km)
      </Row>
      <Row swatch={<Dot color={COLORS.viirs} />}>Hot spot (VIIRS, 375 m); older ones fade</Row>
    </ul>
  );
}
