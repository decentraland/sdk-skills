# Blockchain & NFT Patterns

## Display NFT

```typescript
import { engine, Transform, NftShape, NftFrameType } from '@dcl/sdk/ecs'
import { Vector3, Quaternion, Color4 } from '@dcl/sdk/math'

const nftFrame = engine.addEntity()
Transform.create(nftFrame, {
	position: Vector3.create(8, 2, 8),
	rotation: Quaternion.fromEulerDegrees(0, 0, 0),
})

NftShape.create(nftFrame, {
	urn: 'urn:decentraland:ethereum:erc721:0x06012c8cf97bead5deae237070f9587f8e7a266d:558536',
	color: Color4.White(),
	style: NftFrameType.NFT_CLASSIC,
})
```

`NftFrameType` styles, all prefixed `NFT_`:

- Plain: `NFT_CLASSIC`, `NFT_MINIMAL_WIDE`, `NFT_MINIMAL_GREY`, `NFT_MINIMAL_BLACK`, `NFT_MINIMAL_WHITE`, `NFT_CANVAS`, `NFT_NONE` (no frame)
- Ornate: `NFT_BAROQUE_ORNAMENT`, `NFT_DIAMOND_ORNAMENT`, `NFT_GOLD_EDGES`, `NFT_GOLD_CARVED`, `NFT_GOLD_WIDE`, `NFT_GOLD_ROUNDED`
- Metal: `NFT_METAL_MEDIUM`, `NFT_METAL_WIDE`, `NFT_METAL_SLIM`, `NFT_METAL_ROUNDED`
- Wood: `NFT_WOOD_SLIM`, `NFT_WOOD_WIDE`, `NFT_WOOD_TWIGS`
- Other: `NFT_PINS` (pinned to the wall), `NFT_TAPE` (taped), `NFT_BLOCKY` (pixelated)

## Smart Contracts

### Setup (ABI + Instance)

Store ABI in a separate file:

```typescript
// contracts/myContract.ts
export const abi = [
	{
		constant: true,
		inputs: [{ name: '_owner', type: 'address' }],
		name: 'balanceOf',
		outputs: [{ name: 'balance', type: 'uint256' }],
		type: 'function',
	},
	// ... rest of ABI
]
```

Create contract instance:

```typescript
import { RequestManager, ContractFactory } from 'eth-connect'
import { createEthereumProvider } from '@dcl/sdk/ethereum-provider'
import { abi } from '../contracts/myContract'

executeTask(async () => {
	try {
		// Create web3 provider
		const provider = createEthereumProvider()
		const requestManager = new RequestManager(provider)

		// Create contract at a specific address
		const factory = new ContractFactory(requestManager, abi)
		const contract = (await factory.at(
			'0x2a8fd99c19271f4f04b1b7b9c4f7cf264b626edb'
		)) as any

		// Read data (no gas required)
		const balance = await contract.balanceOf('0x123...abc')
		console.log('Balance:', balance)
	} catch (error) {
		console.log('Contract interaction failed:', error)
	}
})
```

### Write Operations

```typescript
executeTask(async () => {
	try {
		const userData = getPlayer()
		if (!userData || userData.isGuest) return

		// ...create `requestManager` and `contract` as above

		// Write operation — prompts the player to sign the transaction
		const writeResult = await contract.transfer('0xRecipientAddress', 100, {
			from: userData.userId,
			gas: 100000,
			gasPrice: await requestManager.eth_gasPrice(),
		})
		console.log('Transaction hash:', writeResult)
	} catch (error) {
		console.log('Transaction failed:', error)
	}
})
```

### Custom RPC Calls

```typescript
import { sendAsync } from '~system/EthereumController'

const result = await sendAsync({ method: 'eth_blockNumber', params: [] })
console.log('Current block:', result.body)
```

## Gas Price and Balance

```typescript
import { RequestManager } from 'eth-connect'
import { createEthereumProvider } from '@dcl/sdk/ethereum-provider'

executeTask(async () => {
	const provider = createEthereumProvider()
	const requestManager = new RequestManager(provider)

	const gasPrice = await requestManager.eth_gasPrice()
	console.log('Current gas price:', gasPrice)

	const balance = await requestManager.eth_getBalance('0x123...abc', 'latest')
	console.log('Account balance:', balance)
})
```

## dcl-crypto-toolkit Examples

All calls are async; wrap in `executeTask`.

### MANA Operations

```typescript
import * as crypto from 'dcl-crypto-toolkit'

executeTask(async () => {
  // Own MANA balance (number, in MANA)
  const myBalance = await crypto.mana.myBalance()

  // Another address's MANA balance
  const theirBalance = await crypto.mana.balance('0xSomeAddress')

  // Send MANA — send(toAddress, amount, waitConfirm = false)
  await crypto.mana.send('0xRecipientAddress', 10, true)
})
```

### ERC20 Operations

```typescript
executeTask(async () => {
  const tokenAddress = '0xTokenContractAddress'

  // Send tokens — send(contractAddress, toAddress, amount, waitConfirm = false)
  await crypto.currency.send(tokenAddress, '0xRecipient', 1000000000000000000, true)

  // Balance — balance(contractAddress, address); BOTH args required
  const balance = await crypto.currency.balance(tokenAddress, '0xOwner')

  // Allowance / approval
  const allowance = await crypto.currency.allowance(tokenAddress, '0xOwner', '0xSpender')
  const approved = await crypto.currency.isApproved(tokenAddress, '0xOwner', '0xSpender')
  // setApproval(contractAddress, spender, waitConfirm = false, amount?) — amount defaults to max
  await crypto.currency.setApproval(tokenAddress, '0xSpender', true)
})
```

### ERC721/NFT Operations

```typescript
executeTask(async () => {
  const contractAddress = '0xNFTContractAddress'

  // Does the player hold tokens of this contract? Token-gating primitive.
  // checkTokens(contractAddress, tokenIds?) — omit tokenIds to check any token of the contract
  const hasToken = await crypto.nft.checkTokens(contractAddress)
  const hasSpecific = await crypto.nft.checkTokens(contractAddress, [123])

  // Transfer — transfer(contractAddress, toAddress, tokenId, waitConfirm?)
  await crypto.nft.transfer(contractAddress, '0xRecipient', 123, true)

  // Operator approval
  const isApproved = await crypto.nft.isApprovedForAll(contractAddress, '0xHolder', '0xOperator')
  // setApprovalForAll(contractAddress, operator, approved?, waitConfirm?)
  await crypto.nft.setApprovalForAll(contractAddress, '0xOperator', true, true)
})
```

### Marketplace Integration

```typescript
executeTask(async () => {
  const nftAddress = '0xNFTAddress'
  const price = '1000000000000000000' // wei

  // Buy — executeOrder(nftAddress, assetId, price)
  // Gate on authorization + balance first
  if (await crypto.marketplace.isAuthorizedAndHasBalance(price)) {
    await crypto.marketplace.executeOrder(nftAddress, 123, price)
  }

  // Sell — createOrder(nftAddress, assetId, price, expireAt = now + 30d)
  if (!(await crypto.marketplace.isAuthorizedAll())) {
    await crypto.nft.setApprovalForAll(nftAddress, crypto.contract.mainnet.Marketplace, true, true)
  }
  await crypto.marketplace.createOrder(nftAddress, 123, price)

  // Cancel a listing
  await crypto.marketplace.cancelOrder(nftAddress, 123)
})
```

### Estate Fingerprint Verification

When building marketplace integrations that list or verify Estate NFTs, use `getFingerprintV2(uint256 estateId)` on the Estate smart contract to obtain the fingerprint at listing time, and `verifyFingerprint(uint256 estateId, bytes fingerprint)` at execution time. `verifyFingerprint` no longer accepts values from the deprecated `getFingerprint`.

### Sign Message

`crypto.ethereum.signMessageAdvanced` is the only signing export (EIP-712 typed data).

```typescript
executeTask(async () => {
  const signature = await crypto.ethereum.signMessageAdvanced(
    messageToSign, // the data object to sign
    messageName,   // primary type name
    messageType,   // EIP-712 type definition
    domainData     // EIP-712 domain
  )
  // Send signature to your backend to verify the player's identity
})
```

### Custom Contract

`crypto.contract.getContract(contractAddress, abi)` — abi is REQUIRED. Constant address maps: `crypto.contract.mainnet` / `.ropsten` / `.kovan` / `.rinkeby` (infrastructure: MANAToken, Marketplace, LANDRegistry, EstateRegistry, ERC721Bid, DCLRegistrar; plus pre-2021 collection constants only).

```typescript
executeTask(async () => {
  const contract = await crypto.contract.getContract(crypto.contract.mainnet.MANAToken, manaAbi)
  const balance = await contract.balanceOf('0xOwner')
})
```

### Wearable Data

`crypto.wearable.getListOfWearables(filters)` — `filters` requires at least one of `collectionIds` / `wearableIds` / `textSearch`.

```typescript
executeTask(async () => {
  const wearables = await crypto.wearable.getListOfWearables({
    collectionIds: ['urn:decentraland:ethereum:collections-v1:mf_sammichgamer'],
    textSearch: 'sammich',
  })
})
```

## Recipes

### Tip Jar

```typescript
import * as crypto from 'dcl-crypto-toolkit'

const CREATOR_WALLET = '0xYourWalletAddress'

function sendTip(amount: number) {
  executeTask(async () => {
    try {
      const player = getPlayer()
      if (!player || player.isGuest) return

      const balance = await crypto.mana.myBalance()
      if (balance < amount) { console.log('Insufficient MANA'); return }

      await crypto.mana.send(CREATOR_WALLET, amount, true)
      console.log(`Sent ${amount} MANA tip!`)
    } catch (error) {
      console.error('Tip failed:', error)
    }
  })
}
```
