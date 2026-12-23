# Schema types for custom components

Read before using an enum, `OneOf` or `Optional` schema, or on `@dcl/sdk` older than 7.28.0. Which number type to use for timestamps and change detection: `SKILL.md` → *Schema Types*.

| Type                          | Usage                       |
| ----------------------------- | --------------------------- |
| `Schemas.Boolean`             | true/false (there is no `Schemas.Bool`) |
| `Schemas.Int`                 | Integer numbers (32-bit)    |
| `Schemas.Float` / `Schemas.Number` | Decimal numbers (32-bit) |
| `Schemas.String`              | Text strings                |
| `Schemas.Int64`               | Large integers (timestamps) |
| `Schemas.Vector3`             | 3D coordinates              |
| `Schemas.Quaternion`          | Rotations                   |
| `Schemas.Color3`              | RGB colors                  |
| `Schemas.Color4`              | RGBA colors                 |
| `Schemas.Entity`              | Entity reference            |
| `Schemas.Array(innerType)`    | Array of values             |
| `Schemas.Map(spec, default?)` | Nested struct — `spec` is named fields (`{ x: Schemas.Int, ... }`), NOT a homogeneous key→value map |
| `Schemas.Optional(innerType)` | Nullable values             |
| `Schemas.EnumNumber(enumObj, default)` | Numeric enum; `default` is required (e.g. `Schemas.EnumNumber(State, State.Lobby)`) |
| `Schemas.EnumString(enumObj, default)` | String enum; `default` is required |
| `Schemas.OneOf({ ... })`      | Discriminated union (`$case` + payload) |

```typescript
enum Rarity { Common = 0, Rare = 1, Legendary = 2 }

const Loot = engine.defineComponent('game::Loot', {
	rarity: Schemas.EnumNumber<Rarity>(Rarity, Rarity.Common),
	payload: Schemas.OneOf({
		coins: Schemas.Int,
		item: Schemas.String,
	}),
	label: Schemas.Optional(Schemas.String),
})
```

## Schema behavior to rely on (`@dcl/sdk` 7.28.0+)

On an older pin these do not hold: never leave a `OneOf` field unset (serializing it throws and stops the engine tick for the whole scene), and treat `false`, `0` and `''` in an `Optional` or primitive-schema component as unset.

- `Schemas.Optional(...)` holds falsy values: `false`, `0` and `''` round-trip, so `Optional(Schemas.Boolean)` is a real tri-state.
- A `Schemas.OneOf(...)` field the scene never sets is safe: it serializes and reads back as `{}` with no `$case`.
- A component defined directly from a primitive or array schema may hold `0`, `false` or `''`; every accessor treats that as present.
- Component reads are deeply readonly: an array read is a `ReadonlyArray`, so `.push()` does not type-check. Copy it (`[...arr]`) before mutating and write the result back through `getMutable`.
