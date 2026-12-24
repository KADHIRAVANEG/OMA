# Prototype release gate - NOT RELEASED

The editable PCB is a design candidate. ERC/DRC are necessary but insufficient.
No Gerber, drill, assembly-position or production drawing release is authorized.

Required sign-offs: schematic function and pin mapping; true component availability
and current revisions; footprint/lead-form/sample fit; optical current/power window;
rail regulation/ripple/logic margins; copper/annular/drill and solder-mask rules
agreed with the actual fabricator; stack/thickness; mounting/connector approach;
manual solder profile and optical port protection; disclosure/IP review; authorized
assembly and measurement plan. Use signed/date evidence for each sign-off.

On approval, generate fabrication and drill outputs from the same checked KiCad
board, then independently inspect CAM/holes, archive a content-hash manifest and
review first-article assembly. Generate pick-and-place only for fitted components
and a selected assembly process. A passed generic DRC is not manufacturer approval.
No current output directory may be interpreted as a released fabrication package.

See the [Target A optical closure and A1 design direction](../research/target-a-a1-path.md). A0 still fails the analytical reference window; even a conditional passing loss interval does not qualify the drive or hardware.
