---
name: nft-blockchain
description: "NFTs and Web3 in Decentraland scenes: NftShape picture frames, wallet and token-gating checks, MANA/ERC20/NFT payments and marketplace orders (dcl-crypto-toolkit), and smart-contract calls (eth-connect). Use for anything wallet, token or chain related."
---

# NFT and Blockchain in Decentraland

## Display NFT Artwork

Use `NftShape` to show an NFT in a decorative picture frame. Provide the NFT URN and choose a frame style. The image is loaded automatically from the NFT's metadata (fetched through Decentraland's OpenSea proxy, `opensea.decentraland.org`) — any NFT that OpenSea supports can be displayed, across multiple chains.

**NFT URN format:** `urn:decentraland:<chain>:<contractStandard>:<contractAddress>:<tokenId>`
- Example: `urn:decentraland:ethereum:erc721:0x06012c8cf97bead5deae237070f9587f8e7a266d:558536`
- `<chain>` supported values (forwarded verbatim to the OpenSea v2 API; unrecognized chains are rejected): `ethereum`, `matic`, `klaytn`, `bsc`, `arbitrum`, `arbitrum_nova`, `avalanche`, `optimism`, `solana`, `base`, `blast`, `zora`.
- `<contractStandard>` is typically `erc721`. The image is served from the OpenSea response, so contracts OpenSea indexes as `erc1155` also resolve.

Frame styles: `NftFrameType.*` (classic, baroque, gold, metal, wood, minimal, pins, tape, canvas, none…). Code and the full enum: `{baseDir}/references/blockchain-patterns.md` → Display NFT.

## Check Player Wallet

Use `getPlayer()` from `@dcl/sdk/src/players` to get the player's Ethereum address via `player.userId`. Return early on `!player`. Guests have a wallet address too, so token checks work for them as for anyone; don't exclude `isGuest` players from reads (**player-avatar** → *Player Profile Data*).

## Signed Requests

Authenticated backend calls: `signedFetch` / `getHeaders`, with a POST-and-parse example and what the backend must check: **scene-runtime** → *HTTP*.

## Smart Contract Interaction

For direct smart contract calls, use `eth-connect` with `createEthereumProvider` from `@dcl/sdk/ethereum-provider`. Store ABIs in separate files, create a contract instance via `ContractFactory`, then call read (no gas) or write (requires gas, prompts user to sign) functions. Code: `{baseDir}/references/blockchain-patterns.md` → Smart Contracts (setup, write, read).

```bash
npm install eth-connect
```

Wrap all async blockchain calls in `executeTask(async () => { ... })` with a `try`/`catch`: the player can reject, gas can run short, the network can fail.

Gas price and ETH balance (`requestManager.eth_gasPrice()`, `requestManager.eth_getBalance()`), and `sendAsync` from `~system/EthereumController` for RPC calls eth-connect has no helper for: same file → Gas Price and Balance, Custom RPC Calls.

## Opening External URLs / NFT Dialogs

`openExternalUrl` and `openNftDialog({ urn })` are restricted actions: **scene-runtime** → *Restricted Actions*.

## Testing with Sepolia

Develop against the Sepolia testnet: set MetaMask to Sepolia, get test ETH from a faucet, and deploy contracts to Sepolia. Contract addresses differ between mainnet and Sepolia.

## dcl-crypto-toolkit (Higher-Level API)

For common blockchain operations, use `dcl-crypto-toolkit` instead of raw `eth-connect`.

```bash
npm install dcl-crypto-toolkit
```

Import: `import * as crypto from 'dcl-crypto-toolkit'`. Modules: `ethereum`, `mana`, `currency`, `nft`, `marketplace`, `services`, `wearable`, `contract`. There is NO top-level `crypto.signMessage`.

Code for every toolkit row below, with argument order and units: `{baseDir}/references/blockchain-patterns.md` → dcl-crypto-toolkit Examples. Building a marketplace that lists or verifies Estate NFTs: same file → Estate Fingerprint Verification.

## Token Gating

**By NFT ownership:** Use `crypto.nft.checkTokens(contractAddress, tokenIds?)` — returns whether the player holds tokens of that contract. Omit `tokenIds` to check any token of the contract.

**By MANA balance:** Check `crypto.mana.myBalance()` (or `crypto.currency.balance(contractAddress, address)` for other ERC20 tokens) to gate access based on holdings.

**Keep a free path.** A paid or gated area sits beside free gameplay, and a free area shows what the paid one offers; paid upgrades add to the game rather than unlock it.

### Quick Decision Guide

| Task | Use |
|---|---|
| Send MANA | `crypto.mana.send()` |
| Check own MANA balance | `crypto.mana.myBalance()` |
| Check any address's MANA balance | `crypto.mana.balance(address)` |
| Send any ERC20 token | `crypto.currency.send()` |
| Check ERC20 balance | `crypto.currency.balance(contract, address)` |
| ERC20 allowance | `crypto.currency.*` (check / set allowance) |
| Transfer an NFT, manage approvals | `crypto.nft.transfer()`, `crypto.nft.*` |
| Check NFT ownership / token gating | `crypto.nft.checkTokens()` |
| Sell your own Wearable or Emote for Credits, or open the in-game Shop | `openExplorerUiAndWait` (**scene-runtime** → `references/explorer-ui.md`) |
| Buy from marketplace | `crypto.marketplace.executeOrder()` |
| List NFT for sale | `crypto.marketplace.createOrder()` |
| Cancel a listing, check authorization | `crypto.marketplace.cancelOrder()`, `crypto.marketplace.*` |
| Sign a message (EIP-712 typed data with the player's wallet) | `crypto.ethereum.signMessageAdvanced()` |
| Custom smart contract | `eth-connect` (see above) |
| Authenticated API call | `signedFetch` (**scene-runtime**) |
| Tip jar | `{baseDir}/references/blockchain-patterns.md` → Recipes |

## Example scenes

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/5,90-scene-bounds-check — `NftShape.create()` with a live `urn:decentraland:ethereum:erc721:<contract>:<tokenId>` URN, mounted on a moving platform that carries it across the parcel boundary (so it also shows an NFT frame being culled out of bounds).
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/80,-4-restricted-actions — `openNftDialog({ urn })` and `openExternalUrl` driven from React-ECS buttons, alongside every other RestrictedAction. Scenes need no `requiredPermissions` for either (that field only gates smart wearables).
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/66,6-signed-fetch — `signedFetch` on click; no permission needed in a scene.
