// MIDDLE-EARTH telemetry for out-of-process bridges (GZDoom 4.11+).
// Emits Console.Printf lines parsed by integrations/bridge/me_gzdoom_bridge.py
// Run GZDoom with +logfile <path> or pipe stdout; see docs/INTEGRATION_REAL_GAMES.md

class ME_BridgeHandler : StaticEventHandler
{
	int throttle;

	override void OnRegister()
	{
		Console.Printf("ME_BRIDGE boot handler=ME_BridgeHandler\n");
	}

	override void WorldTick()
	{
		throttle++;
		// ~8–9 Hz at 35 Hz tics; reduce log volume.
		if ((throttle & 3) != 0)
			return;

		if (!playeringame[0])
			return;

		let mo = players[0].mo;
		if (mo == null)
			return;

		String line = String.Format(
			"ME_BRIDGE x=%f y=%f ang=%f map=%s\n",
			mo.pos.x,
			mo.pos.y,
			mo.angle,
			level.MapName
		);
		Console.Printf(line);
	}
}
