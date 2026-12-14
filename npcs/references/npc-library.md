# dcl-npc-toolkit reference

## Installation & Import

To install the NPC toolkit, run the following command:

```bash
npm i dcl-npc-toolkit
```

Then import the toolkit in your code:

```typescript
import * as npc from 'dcl-npc-toolkit'
```

The toolkit's `Dialog` type is available as `npc.Dialog`.

Then you can use the toolkit to create NPCs.


## Basic NPC Creation

### Create Simple NPC
```typescript
const npcEntity = engine.addEntity()

// Add avatar shape component
AvatarShape.create(npcEntity, {
  id: 'npc-001',                    // Required: unique identifier
  name: 'Guide NPC',                // Display name (optional, default: "NPC")
  bodyShape: 'urn:decentraland:off-chain:base-avatars:BaseMale', // Optional
  wearables: [                      // Optional: array of wearable URNs
    'urn:decentraland:off-chain:base-avatars:blue_tshirt',
    'urn:decentraland:off-chain:base-avatars:brown_pants'
  ],
  emotes: [],                       // Optional: array of emote URNs
  eyeColor: Color3.create(0.3, 0.7, 0.9),    // Optional
  skinColor: Color3.create(0.8, 0.6, 0.5),   // Optional
  hairColor: Color3.create(0.1, 0.1, 0.1),   // Optional
  talking: false                    // Optional: shows voice chat indicator
})

// Position the NPC
Transform.create(npcEntity, {
  position: Vector3.create(8, 0.25, 8),
  rotation: { x: 0, y: 0, z: 0, w: 1 }
})
```

### Create NPC with Random Appearance
```typescript
const randomNPC = engine.addEntity()
AvatarShape.create(randomNPC, {
  id: 'random-npc-' + Math.random().toString(36).substr(2, 9)
})
Transform.create(randomNPC, {
  position: Vector3.create(4, 0.25, 4)
})
```

### Create NPC with toolkit (GLB + dialog)
```typescript
import * as npc from 'dcl-npc-toolkit'

// Use the toolkit to instantiate an NPC from a GLB with a simple dialog and activation callback
const guideDialog: npc.Dialog[] = [{ text: 'Welcome!', isEndOfDialog: true }]

const guide = npc.create(
  {
    position: { x: 8, y: 0, z: 8 },
    rotation: { x: 0, y: 0, z: 0, w: 1 },
    scale: { x: 1, y: 1, z: 1 }
  },
  {
    type: npc.NPCType.CUSTOM,
    model: { src: 'models/guide.glb' },
    onActivate: () => {
      // Called on activation; open the dialog via talk()
      npc.talk(guide, guideDialog)
    }
  }
)
```

## NPC Animations & Emotes

### Play Predefined Emotes
```typescript
// Set NPC to play a predefined emote
AvatarShape.create(npc, {
  id: 'animated-npc',
  expressionTriggerId: 'wave'  // 'clap', 'dance', 'robot', etc.
})

// Change emote dynamically
AvatarShape.getMutable(npc).expressionTriggerId = 'clap'
```

### Available Predefined Emotes
```typescript
// Social emotes
'wave', 'fistpump', 'robot', 'raiseHand', 'clap', 'money', 'kiss', 'tik', 'hammer', 'tektonik', 'dontsee', 'handsair', 'shrug', 'disco', 'dab', 'headexplode', 'dance', 'cry'

// Action emotes
'buttonDown', 'buttonFront', 'getHit', 'knockOut', 'lever', 'openChest', 'openDoor', 'punch', 'push', 'swingWeaponOneHand', 'swingWeaponTwoHands', 'throw'

// Sitting emotes
'sittingChair1', 'sittingChair2', 'sittingGround1', 'sittingGround2'
```

### Custom Emotes (Advanced)
Play a custom emote by setting `expressionTriggerId` to a scene `_emote.glb` path or a published Marketplace emote URN (the URN form is read from source, not yet seen in-world); listing it in `emotes` is not needed (SKILL.md → *Playing expressions on an AvatarShape NPC*).
```typescript
AvatarShape.getMutable(npc).expressionTriggerId = 'urn:decentraland:matic:collections-v2:<contract>:<itemId>'
```

## NPC Appearance Management

### Copy Player Appearance
```typescript
function copyPlayerAppearance(npcEntity: Entity) {
  const playerData = getPlayer()
  
  if (!playerData || !playerData.wearables) return
  
  const mutableNPC = AvatarShape.getMutable(npcEntity)
  
  // Copy wearables
  mutableNPC.wearables = playerData.wearables
  
  // Copy avatar base properties
  mutableNPC.bodyShape = playerData.avatar?.bodyShapeUrn
  mutableNPC.eyeColor = playerData.avatar?.eyesColor
  mutableNPC.skinColor = playerData.avatar?.skinColor
  mutableNPC.hairColor = playerData.avatar?.hairColor
}
```

### Update NPC Properties
```typescript
// Update NPC name
AvatarShape.getMutable(npc).name = 'New Name'

// Update talking status. This is scene -> engine: it draws the green voice bars on the puppet.
// The read-only player-side counterpart is AvatarBase.talking (real microphone activity,
// see player-avatar); the two are unrelated.
AvatarShape.getMutable(npc).talking = true

// Update wearables
AvatarShape.getMutable(npc).wearables = [
  'urn:decentraland:off-chain:base-avatars:red_tshirt',
  'urn:decentraland:off-chain:base-avatars:black_pants'
]

// Update colors
AvatarShape.getMutable(npc).eyeColor = Color3.create(1, 0, 0)  // Red eyes
AvatarShape.getMutable(npc).skinColor = Color3.create(0.9, 0.8, 0.7)
AvatarShape.getMutable(npc).hairColor = Color3.create(0.8, 0.6, 0.4)
```

## NPC Interaction Systems

### Click Interaction
```typescript
import { pointerEventsSystem, InputAction } from '@dcl/sdk/ecs'

// Add click interaction to NPC
pointerEventsSystem.onPointerDown(
  {
    entity: npc,
    opts: { 
      button: InputAction.IA_POINTER, 
      hoverText: 'Talk to NPC' 
    }
  },
  () => {
    console.log('NPC clicked!')
    // Handle NPC interaction
    handleNPCInteraction(npc)
  }
)
```

### Proximity Interaction (TriggerArea)
```typescript
// Use SDK7 TriggerArea directly (no @dcl-sdk/utils)
import { TriggerArea, triggerAreaEventsSystem, ColliderLayer } from '@dcl/sdk/ecs'

// Spherical trigger on a child entity: the area's size is its Transform.scale
// (sphere radius = scale / 2), so scaling the NPC entity itself would scale the model
const zone = engine.addEntity()
Transform.create(zone, { parent: npcEntity, scale: Vector3.create(6, 6, 6) }) // radius 3
TriggerArea.setSphere(zone, ColliderLayer.CL_PLAYER)

// Listen for player entering/leaving
triggerAreaEventsSystem.onTriggerEnter(zone, () => {
  showNPCDialogue(npcEntity)
})
triggerAreaEventsSystem.onTriggerExit(zone, () => {
  hideNPCDialogue()
})
```

## NPC Dialogue Systems

### Simple Text Dialogue
```typescript
import * as npc from 'dcl-npc-toolkit'

// Create a talking NPC using the toolkit's Dialog[]
const greeterDialog: npc.Dialog[] = [
  { text: "Hello! I'm your guide. How can I help you today?", isEndOfDialog: true }
]

const greeter = npc.create(
  { position: { x: 8, y: 0, z: 8 }, rotation: { x: 0, y: 0, z: 0, w: 1 }, scale: { x: 1, y: 1, z: 1 } },
  {
    type: npc.NPCType.CUSTOM,
    model: { src: 'models/greeter.glb' },
    onActivate: () => {
      // Open the dialog via talk() when activated
      npc.talk(greeter, greeterDialog)
    }
  }
)
```

### Multi-Choice Dialogue
```typescript
import * as npc from 'dcl-npc-toolkit'

// A multi-choice dialog flow using toolkit Dialog[]
const questGiverDialog: npc.Dialog[] = [
  {
    text: 'Welcome, traveler! What do you seek?',
    isQuestion: true,
    // Keep button labels short (~15 chars). Longer labels are visually truncated.
    buttons: [
      { label: 'About this place', goToDialog: 1 },
      { label: 'Give me a quest', goToDialog: 2 },
      { label: 'Goodbye', goToDialog: 3 }
    ]
  },
  { text: 'These lands are rich with secrets and stories.', isEndOfDialog: true },
  { text: 'Take this task and return victorious!', isEndOfDialog: true },
  { text: 'Safe travels!', isEndOfDialog: true }
]

const questGiver = npc.create(
  { position: { x: 10, y: 0, z: 10 }, rotation: { x: 0, y: 0, z: 0, w: 1 }, scale: { x: 1, y: 1, z: 1 } },
  {
    type: npc.NPCType.CUSTOM,
    model: { src: 'models/quest_giver.glb' },
    onActivate: () => {
      npc.talk(questGiver, questGiverDialog)
    }
  }
)
```

## Dialog Types Reference

| Property | Type | Description |
|---|---|---|
| `text` | `string` | The dialog text displayed to the player. Required. |
| `isEndOfDialog` | `boolean` | If true, closes the dialog window after this step. |
| `isQuestion` | `boolean` | If true, shows button choices instead of auto-advancing. |
| `buttons` | `ButtonData[]` | Choice buttons shown when `isQuestion` is true. See ButtonData fields below. |
| `typeSpeed` | `number` | Speed of the typewriter text effect (characters per second). |
| `triggeredByNext` | `() => void` | Callback executed when this dialog step is reached. |

Note: `goToDialog` is a **ButtonData** field only (see below) — it does not exist at the Dialog step level. There are no `ifPressE` / `ifPressF` fields.

### ButtonData fields

| Property | Type | Description |
|---|---|---|
| `label` | `string` | Text shown on the button. **Keep short — see warning below.** |
| `goToDialog` | `number \| string` | Index or name of the next dialog entry when this button is pressed. |
| `triggeredActions` | `() => void` | Callback run when this button is pressed. |
| `fontSize` | `number` | Font size for the label. Default `16`. |
| `size` | `number \| 'auto'` | Width override for the button. Default uses fixed button width. |
| `offsetX` | `number` | Horizontal offset for the label. |
| `offsetY` | `number` | Vertical offset for the label. |

### WARNING: Button label length is visually clipped

Button labels in the NPC dialog UI are rendered with `textWrap: 'nowrap'` inside a fixed-width button slot (`maxWidth` ~217px scaled, default `fontSize: 16`). Labels longer than the button width are **silently truncated visually** — no ellipsis, no wrapping, no warning. The string in the data is unchanged; only the rendered display is cut off.

**Empirically observed limit at default font size: ~15 characters.** Examples seen truncating:
- `"I'm not interested."` rendered as `"I'm not interes"`
- `"Tell me more..."` rendered as `"Tell me mo"`

**Guidance for labels:**
- Prefer short, imperative phrases. Good: `"Yes"`, `"No thanks"`, `"Tell me more"`, `"Decline"`, `"Accept quest"`, `"Goodbye"`. Avoid: full sentences, trailing punctuation like `"..."` or `"."`.
- Aim for **<= 15 characters** at default font size to be safe.
- If a longer label is unavoidable, lower `fontSize` (e.g. `12`) and/or set an explicit `size` on the button to widen it. There is no SDK-enforced maximum length — only visual clipping.
- This affects only the UI dialog (HUD); speech bubbles do not show buttons.

**Type note:** `buttons?: ButtonData[]` is part of the `Dialog` type. No cast (`as unknown as Dialog` / `as Dialog`) is needed when using `isQuestion` with `buttons`.

### Toolkit Dialog UI vs Bubble UI (SDK7)

When opening dialogs on an EXISTING entity (not created via `npc.create`), the toolkit expects internal per-NPC data to exist. Otherwise, UI helpers (e.g., `getTheme`, `displayDialog`) may crash.

- UI Dialog (React HUD)
  1) Mount the toolkit UI once in your scene UI. Always pass `{ virtualWidth: 1920, virtualHeight: 1080 }` as the second argument to `ReactEcsRenderer.setUiRenderer` so dialog layouts the toolkit ships are positioned against a known reference resolution:
  ```typescript
  import { NpcUtilsUi } from 'dcl-npc-toolkit'

  ReactEcsRenderer.setUiRenderer(() => (
    <UiEntity uiTransform={{ width: '100%', height: '100%', positionType: 'absolute' }}>
      <NpcUtilsUi />
    </UiEntity>
  ), { virtualWidth: 1920, virtualHeight: 1080 })
  ```
  2) Ensure the NPC has toolkit dialog data before opening a window:
  ```typescript
  import { addDialog } from 'dcl-npc-toolkit/dist/dialog'
  import { openDialogWindow } from 'dcl-npc-toolkit'
  import { npcDataComponent } from 'dcl-npc-toolkit/dist/npc'

  function ensureNpcToolkitData(entity: Entity) {
    if (npcDataComponent.has(entity)) return
    npcDataComponent.set(entity as any, {
      introduced: false,
      inCooldown: false,
      coolDownDuration: 5,
      faceUser: undefined,
      walkingSpeed: 2,
      walkingAnim: undefined,
      pathData: undefined,
      currentPathData: [],
      manualStop: false,
      pathIndex: 0,
      state: 'standing',
      idleAnim: 'Idle',
      hasBubble: false,
      turnSpeed: 2,
      theme: 'https://decentraland.org/images/ui/light-atlas-v3.png',
      bubbleXOffset: 0,
      bubbleYOffset: 0,
      lastPlayedAnim: 'Idle'
    })
  }

  // On setup
  addDialog(npcEntity)           // required for dialog state
  ensureNpcToolkitData(npcEntity) // required for UI helpers

  // On click
  openDialogWindow(npcEntity, dialogs, startIndex)
  ```

- Bubble Dialog (world-space speech bubbles)
  1) Initialize a bubble instance per entity BEFORE calling `talkBubble`:
  ```typescript
  import { addDialog } from 'dcl-npc-toolkit/dist/dialog'
  import { createDialogBubble } from 'dcl-npc-toolkit/dist/bubble'
  import { talkBubble } from 'dcl-npc-toolkit'

  addDialog(npcEntity)
  createDialogBubble(npcEntity)
  talkBubble(npcEntity, dialogs, startIndex)
  ```

Common symptoms and fixes:
- Error: "Cannot set properties of undefined (setting 'script')" in bubble.js → Missing `createDialogBubble(npc)` before `talkBubble`.
- Error in `<NpcUtilsUi>` caused by `getTheme`/`displayDialog` → Missing `npcDataComponent` for that entity; call `addDialog` and ensure a minimal `npcDataComponent.set(...)` exists before `openDialogWindow`.

### Standalone windows from `createDialogWindow()`

`createDialogWindow(portrait, sound)` only calls `addDialog(...)` (sets `npcDialogComponent`), not `npcDataComponent`. When the window opens, `getTheme()` reads `npcDataComponent.get(activeNPC).theme` and the UI crashes with `"Cannot read properties of undefined (reading 'theme')"`. NPCs built with `create()` / `createNPC` have `npcDataComponent` set and never hit this. After `createDialogWindow`, set it with a valid theme:

```typescript
import { createDialogWindow } from 'dcl-npc-toolkit'
import { npcDataComponent } from 'dcl-npc-toolkit/dist/npc'
import { lightTheme } from 'dcl-npc-toolkit/dist/ui'

const window = createDialogWindow(portrait, sound)
npcDataComponent.set(window, {
  introduced: false, inCooldown: false, coolDownDuration: 5,
  faceUser: undefined, walkingSpeed: 2, walkingAnim: undefined,
  pathData: undefined, currentPathData: [], manualStop: false,
  pathIndex: 0, state: 'standing', idleAnim: 'Idle', hasBubble: false,
  turnSpeed: 2, theme: lightTheme, bubbleXOffset: 0, bubbleYOffset: 0,
  lastPlayedAnim: 'Idle', volume: 0.5,
})
```

## NPC Movement & Behavior

### Simple Path Following
```typescript
function createPatrollingNPC() {
  // Create NPC via toolkit (handles walk/idle animations)
  const patrollingNPC = npc.create(
    { position: { x: 0, y: 0, z: 0 }, rotation: { x: 0, y: 0, z: 0, w: 1 }, scale: { x: 1, y: 1, z: 1 } },
    {
      type: npc.NPCType.CUSTOM,
      model: { src: 'models/guard.glb' },
      onActivate: () => {}
    }
  )
  
  // Define patrol path
  const patrolPath = [
    Vector3.create(0, 0.25, 0),
    Vector3.create(5, 0.25, 0),
    Vector3.create(5, 0.25, 5),
    Vector3.create(0, 0.25, 5),
    Vector3.create(0, 0.25, 0)
  ]
  
  // Start walking animation via toolkit (handles walk/idle clips)
  // import * as npc from 'dcl-npc-toolkit'
  // Signature: playAnimation(npc, animName, noLoop?, duration?)
  // noLoop=true plays the clip ONCE; omit it (or pass false) for a looping walk cycle.
  npc.playAnimation(patrollingNPC, 'Walk')

  // Patrol using Tween helpers; keep looping
  Tween.setMove(patrollingNPC, patrolPath[0], patrolPath[1], 4000, EasingFunction.EF_LINEAR)
  TweenSequence.create(patrollingNPC, {
    sequence: [
      { duration: 4000, easingFunction: EasingFunction.EF_LINEAR, mode: Tween.Mode.Move({ start: patrolPath[1], end: patrolPath[2] }) },
      { duration: 4000, easingFunction: EasingFunction.EF_LINEAR, mode: Tween.Mode.Move({ start: patrolPath[2], end: patrolPath[3] }) },
      { duration: 4000, easingFunction: EasingFunction.EF_LINEAR, mode: Tween.Mode.Move({ start: patrolPath[3], end: patrolPath[4] }) }
    ],
    loop: TweenLoop.TL_RESTART
  })
  
  return patrollingNPC
}
```

### NPC Following Player
```typescript
function createFollowingNPC() {
  // Create NPC via toolkit
  const followingNPC = npc.create(
    { position: { x: 2, y: 0, z: 2 }, rotation: { x: 0, y: 0, z: 0, w: 1 }, scale: { x: 1, y: 1, z: 1 } },
    {
      type: npc.NPCType.CUSTOM,
      model: { src: 'models/companion.glb' },
      onActivate: () => {}
    }
  )
  
  // System to make NPC follow player (read player via engine.PlayerEntity)
  engine.addSystem(() => {
    if (!Transform.has(engine.PlayerEntity)) return
    const playerPos = Transform.get(engine.PlayerEntity).position
    
    const npcTransform = Transform.getMutable(followingNPC)
    const currentPos = npcTransform.position
    
    // Calculate direction to player
    const direction = Vector3.subtract(playerPos, currentPos)
    const distance = Vector3.length(direction)
    
    // Only follow if player is within range
    if (distance > 3 && distance < 10) {
      const normalizedDir = Vector3.normalize(direction)
      const newPos = Vector3.add(currentPos, Vector3.scale(normalizedDir, 0.05))
      npcTransform.position = newPos
      
      // Make NPC face player
      const lookAtRotation = Quaternion.lookRotation(normalizedDir)
      npcTransform.rotation = lookAtRotation
    }
  })
  
  return followingNPC
}
```

## NPC State Management

### Toolkit-managed NPC state
```typescript
// The toolkit tracks basic interaction state and dialog progression internally.
// Prefer defining behavior via npc.create options and Dialog[] rather than custom components.

const merchantDialog: npc.Dialog[] = [
  { text: 'Welcome to my shop!', isEndOfDialog: true }
]

const merchant = npc.create(
  { position: { x: 8, y: 0, z: 8 }, rotation: { x: 0, y: 0, z: 0, w: 1 }, scale: { x: 1, y: 1, z: 1 } },
  {
    type: npc.NPCType.CUSTOM,
    model: { src: 'models/merchant.glb' },
    onActivate: () => {
      npc.talk(merchant, merchantDialog)
    }
  }
)
```

### Interaction flow
```typescript
// Clicks are handled via the toolkit's onActivate; use TriggerArea for proximity prompts if needed.
const helperDialog: npc.Dialog[] = [{ text: 'Need assistance?', isEndOfDialog: true }]

const helper = npc.create(
  { position: { x: 6, y: 0, z: 6 }, rotation: { x: 0, y: 0, z: 0, w: 1 }, scale: { x: 1, y: 1, z: 1 } },
  {
    type: npc.NPCType.CUSTOM,
    model: { src: 'models/helper.glb' },
    onActivate: () => npc.talk(helper, helperDialog)
  }
)
```

## NPC Multiplayer Considerations

### Syncing NPC State
```typescript
import { syncEntity } from '@dcl/sdk/network'

function createSyncedNPC() {
  const syncedNPC = engine.addEntity()
  
  AvatarShape.create(syncedNPC, {
    id: 'synced-npc',
    name: 'Multiplayer NPC'
  })
  
  Transform.create(syncedNPC, {
    position: Vector3.create(4, 0.25, 4)
  })
  
  // Sync NPC position and state across all players
  syncEntity(syncedNPC, [
    Transform.componentId,
    AvatarShape.componentId
  ], 1) // Unique network ID
  
  return syncedNPC
}
```

### NPC Message Bus Communication
```typescript
import { MessageBus } from '@dcl/sdk/message-bus'

const messageBus = new MessageBus()

// Send NPC interaction message
function sendNPCInteraction(npcId: string, playerId: string, action: string) {
  messageBus.emit('npc-interaction', {
    npcId,
    playerId,
    action,
    timestamp: Date.now()
  })
}

// Listen for NPC interactions
messageBus.on('npc-interaction', (message) => {
  console.log(`NPC ${message.npcId} interacted by ${message.playerId} with action ${message.action}`)
  // Handle the interaction for all players
})
```

## Common NPC Patterns

### NPC with Multiple Dialogue States
```typescript
function createAdvancedNPC() {
  // Multi-step dialog with branching via toolkit only
  const advancedDialog: npc.Dialog[] = [
    { text: 'Hello traveler! I have a quest for you.', isQuestion: true, buttons: [
      // Short labels — long labels get visually clipped (~15 char limit at default font).
      { label: 'About the quest', goToDialog: 1 },
      { label: 'Pass for now', goToDialog: 2 }
    ] },
    { text: 'Retrieve the ancient token from the ruins to the east.', isEndOfDialog: true },
    { text: 'Come back if you change your mind!', isEndOfDialog: true }
  ]

  const advancedNPC = npc.create(
    { position: { x: 8, y: 0, z: 8 }, rotation: { x: 0, y: 0, z: 0, w: 1 }, scale: { x: 1, y: 1, z: 1 } },
    {
      type: npc.NPCType.CUSTOM,
      model: { src: 'models/quest_giver.glb' },
      onActivate: () => npc.talk(advancedNPC, advancedDialog)
    }
  )
  return advancedNPC
}
```

### NPC with Inventory/Shop System
```typescript
interface ShopItem {
  id: string
  name: string
  price: number
  description: string
}

function createShopNPC() {
  const shopNPC = engine.addEntity()
  
  AvatarShape.create(shopNPC, {
    id: 'shop-npc',
    name: 'Merchant'
  })
  
  Transform.create(shopNPC, {
    position: Vector3.create(8, 0.25, 8)
  })
  
  // Add shop interaction
  pointerEventsSystem.onPointerDown(
    {
      entity: shopNPC,
      opts: { button: InputAction.IA_POINTER, hoverText: 'Open Shop' }
    },
    () => openShop(shopNPC)
  )
  
  return shopNPC
}

function openShop(npcEntity: Entity) {
  const shopItems: ShopItem[] = [
    { id: 'sword', name: 'Magic Sword', price: 100, description: 'A powerful weapon' },
    { id: 'potion', name: 'Health Potion', price: 25, description: 'Restores health' },
    { id: 'shield', name: 'Iron Shield', price: 75, description: 'Provides protection' }
  ]
  
  ReactEcsRenderer.setUiRenderer(() => (
    <UiEntity
      uiTransform={{
        width: 500,
        height: 400,
        positionType: 'absolute',
        position: { top: '50%', left: '50%' },
        margin: { top: -200, left: -250 }
      }}
      uiBackground={{ color: Color4.create(0.1, 0.1, 0.1, 0.95) }}
    >
      <Label
        value="Merchant's Shop"
        color={Color4.White()}
        fontSize={24}
        textAlign="middle-center"
        uiTransform={{ width: '100%', height: 50 }}
      />
      
      {shopItems.map((item, index) => (
        <UiEntity key={index} uiTransform={{ width: '100%', height: 80, margin: { top: 10 } }}>
          <Label
            value={`${item.name} - ${item.price} coins`}
            color={Color4.White()}
            fontSize={16}
            uiTransform={{ width: '70%', height: 40 }}
          />
          <Button
            value="Buy"
            variant="primary"
            fontSize={14}
            onMouseDown={() => buyItem(item)}
            uiTransform={{ width: '25%', height: 40, position: { right: 0 } }}
          />
        </UiEntity>
      ))}
      
      <Button
        value="Close"
        variant="secondary"
        fontSize={16}
        onMouseDown={() => ReactEcsRenderer.setUiRenderer(() => null, { virtualWidth: 1920, virtualHeight: 1080 })}
        uiTransform={{ width: 100, height: 40, position: { bottom: 10, left: '50%' }, margin: { left: -50 } }}
      />
    </UiEntity>
  ), { virtualWidth: 1920, virtualHeight: 1080 })
}

function buyItem(item: ShopItem) {
  console.log(`Bought ${item.name} for ${item.price} coins`)
  // Implement actual purchase logic here
}
```

## Advanced NPC Patterns

### Quest Giver NPC (State-Tracked)

Track quest state externally and swap dialog arrays based on progress:

```typescript
import * as npc from 'dcl-npc-toolkit'

let questState: 'not_started' | 'in_progress' | 'completed' = 'not_started'

const questDialogsNotStarted: npc.Dialog[] = [
  { text: 'I need someone brave. Will you help?', isQuestion: true, buttons: [
    { label: 'Accept quest', goToDialog: 1 },
    { label: 'Not now', goToDialog: 2 }
  ]},
  { text: 'Find the lost artifact in the cave to the north!', triggeredByNext: () => { questState = 'in_progress' }, isEndOfDialog: true },
  { text: 'Come back when you are ready.', isEndOfDialog: true }
]

const questDialogsInProgress: npc.Dialog[] = [
  { text: 'Have you found the artifact yet? Keep looking!', isEndOfDialog: true }
]

const questDialogsCompleted: npc.Dialog[] = [
  { text: 'You found it! You are a true hero. Here is your reward.', isEndOfDialog: true }
]

const questNPC = npc.create(
  { position: { x: 10, y: 0, z: 10 }, rotation: { x: 0, y: 0, z: 0, w: 1 }, scale: { x: 1, y: 1, z: 1 } },
  {
    type: npc.NPCType.CUSTOM,
    model: { src: 'models/quest_giver.glb' },
    onActivate: () => {
      let dialogs = questDialogsNotStarted
      if (questState === 'in_progress') dialogs = questDialogsInProgress
      if (questState === 'completed') dialogs = questDialogsCompleted
      npc.openDialogWindow(questNPC, dialogs, 0)
    }
  }
)
```

### Guard NPC (Access Control)

Blocks a path and only lets the player pass after a dialog condition is met:

```typescript
let hasAccess = false

const guardDialogs: npc.Dialog[] = [
  { text: 'Halt! You cannot pass without the key.', isQuestion: true, buttons: [
    { label: 'I have the key', goToDialog: 1 },
    { label: 'I will find it', goToDialog: 2 }
  ]},
  { text: 'Very well, you may pass.', triggeredByNext: () => { hasAccess = true; removeBarrier() }, isEndOfDialog: true },
  { text: 'Return when you have it.', isEndOfDialog: true }
]
```

## NPC Configuration Options

Options passed as the second argument to `npc.create`:

| Option | Type | Description |
|---|---|---|
| `type` | `NPCType` | `npc.NPCType.CUSTOM` for a GLB model (or `NPCType.AVATAR`). |
| `model` | `string \| PBGltfContainer \| PBAvatarShape` | Path to the GLB model file (e.g. `'models/npc.glb'`) or a component value. |
| `onActivate` | `(other: Entity) => void` | **Required.** Callback when the NPC is clicked/activated — open dialogue here via `npc.talk(...)`. There is no `dialog` create option. |
| `faceUser` | `boolean` | NPC rotates to face the player during interaction. |
| `coolDownDuration` | `number` | Seconds before NPC can be activated again (default 5). |
| `onWalkAway` | `(other: Entity) => void` | Callback when the player walks away during dialog. |
| `idleAnim` | `string` | Name of the idle animation clip in the GLB. |
| `walkingAnim` | `string` | Name of the walking animation clip in the GLB. |
| `pathData` | `FollowPathData` | Path to walk; movement speed comes from `pathData.speed` (default 2) — there is no top-level `walkingSpeed` option. |
| `turningSpeed` | `number` | Rotation speed when turning to face the player (default 2). |
| `textBubble` | `boolean` | Enable world-space speech bubble instead of HUD dialog. |
| `bubbleXOffset` | `number` | Horizontal offset for the speech bubble. |
| `bubbleYOffset` | `number` | Vertical offset for the speech bubble. |

## Performance Optimization

### NPC Pool Management
```typescript
class NPCPool {
  private activeNPCs: Entity[] = []
  private inactiveNPCs: Entity[] = []
  private maxNPCs: number = 10
  
  createNPC(position: Vector3): Entity {
    let npc: Entity
    
    if (this.inactiveNPCs.length > 0) {
      npc = this.inactiveNPCs.pop()!
      Transform.getMutable(npc).position = position
    } else if (this.activeNPCs.length < this.maxNPCs) {
      npc = this.createNewNPC(position)
    } else {
      // Reuse oldest NPC
      npc = this.activeNPCs.shift()!
      Transform.getMutable(npc).position = position
    }
    
    this.activeNPCs.push(npc)
    return npc
  }
  
  private createNewNPC(position: Vector3): Entity {
    const npc = engine.addEntity()
    
    AvatarShape.create(npc, {
      id: 'pool-npc-' + Math.random().toString(36).substr(2, 9)
    })
    
    Transform.create(npc, { position })
    
    return npc
  }
  
  deactivateNPC(npc: Entity) {
    const index = this.activeNPCs.indexOf(npc)
    if (index > -1) {
      this.activeNPCs.splice(index, 1)
      this.inactiveNPCs.push(npc)
    }
  }
}

// Usage
const npcPool = new NPCPool()
const npc1 = npcPool.createNPC(Vector3.create(4, 0.25, 4))
const npc2 = npcPool.createNPC(Vector3.create(8, 0.25, 8))
```

## Best Practices

### NPC Design Guidelines
```typescript
// 1. Use unique IDs for all NPCs
const npcId = 'unique-npc-' + Date.now() + '-' + Math.random().toString(36).substr(2, 9)

// 2. Set appropriate interaction ranges
const INTERACTION_RANGE = 3
const DIALOGUE_RANGE = 5

// 3. Implement proper state management
enum NPCBehavior {
  IDLE = 'idle',
  WALKING = 'walking',
  TALKING = 'talking',
  WORKING = 'working'
}

// 4. Use cooldowns for interactions
const INTERACTION_COOLDOWN = 2000 // 2 seconds

// 5. Provide clear visual feedback
function addNPCHighlight(npc: Entity) {
  // Add visual indicator when player is close
  const highlight = engine.addEntity()
  Transform.create(highlight, { parent: npc })
  MeshRenderer.setSphere(highlight)
  Material.setPbrMaterial(highlight, {
    albedoColor: Color4.create(1, 1, 0, 0.3),
    transparencyMode: MaterialTransparencyMode.MTM_ALPHA_BLEND
  })
}
```

### Memory Management
```typescript
// Clean up NPCs when they're no longer needed
function cleanupNPC(npc: Entity) {
  // Remove all components
  engine.removeEntity(npc)
  
  // Clear any UI associated with this NPC
  if (currentDialogueNPC === npc) {
    hideNPCDialogue()
  }
}

// Batch NPC operations for better performance
function updateAllNPCs() {
  const npcs = engine.getEntitiesWith(AvatarShape)
  
  for (const [entity, avatarShape] of npcs) {
    // Batch update logic here
    updateNPCBehavior(entity, avatarShape)
  }
}
```
description:
globs:
alwaysApply: false
---
