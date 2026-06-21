// Renders a top-down ceiling view of the room with fixture markers.
export default function PlacementGrid({ room, placement }) {
  const PAD = 30;
  const W = 460, H = 280;
  const sx = (W - 2*PAD) / room.length;
  const sy = (H - 2*PAD) / room.width;
  const s  = Math.min(sx, sy);
  const ox = PAD + (W - 2*PAD - room.length * s) / 2;
  const oy = PAD + (H - 2*PAD - room.width  * s) / 2;

  return (
    <div className="svg-wrap">
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
        <rect x={ox} y={oy}
              width={room.length * s}
              height={room.width * s}
              fill="#1a2030" stroke="#3a4258" strokeWidth="1" />
        {placement.points.map((p, i) => {
          const cx = ox + p.x_m * s;
          const cy = oy + p.y_m * s;
          return (
            <g key={i}>
              <circle cx={cx} cy={cy} r="6" fill="#3a6df0" stroke="#fff" strokeWidth="1" />
              <text x={cx + 9} y={cy + 4} fontSize="10" fill="#cdd3e1">
                {i + 1}
              </text>
            </g>
          );
        })}
        <text x={ox} y={oy - 8} fontSize="10" fill="#8a93a6">
          {room.length} m × {room.width} m  (ceiling view)
        </text>
      </svg>
    </div>
  );
}
