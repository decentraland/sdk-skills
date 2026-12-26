# The `asset-packs::Script` `layout` field

Only for setting `asset-packs::Script` by hand (MCP `set_component` or editing `main.composite`). When the scene is open in the Creator Hub, the MCP's `attach_script` builds the component from the script path (**creator-hub-mcp**).

## Shape

The component value is `{ value: [{ path: string, priority: number, layout?: string }] }`. `layout` is a JSON string:

```json
{"params":{"paramName":{"type":"<type>","value":<value>,"optional":true,"tooltip":"…"}}}
```

`type` is one of:

- `string`, `number`, `boolean`, `slider` (+ `min`, `max`, `step`), `enum` (+ `options: string[]`), `entity` (+ optional `components: string[]`)
- `action`: `value` is `{entity: Entity, action: string}` and becomes an `ActionCallback`; calling it emits that action on that entity with an empty payload
- `object` (+ `fields`: one param per member), `array` (+ `item`: the element's param), `color`: shapes in [`script-params.md`](script-params.md) → *How these appear in `layout`*

`optional` and `tooltip` (from `@param`) are optional on every param.

`layout` also carries `actions` (from `@action` methods) and `events` (from `@event` tags), plus an `error` string when parsing failed. They drive editor features, so **spread the existing layout and overwrite only the param you change**.

## How params reach the constructor

**Params are positional, not named.** The runtime takes the values of `params` in insertion order and calls `new ScriptClass(src, entity, ...values)`. So the key order must match the constructor order after `src` and `entity`, and every param up to the last one you set must be present.

## Example

For `constructor(src, entity, colorA: string, rate: number, startPlaying: boolean)`:

```json
{"params":{"colorA":{"type":"string","value":"#ff33e6"},"rate":{"type":"number","value":35},"startPlaying":{"type":"boolean","value":true}}}
```
