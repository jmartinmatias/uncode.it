# lens — Functional Optics

## Core Operations

#### `lens(getter, setter) → lens`
Create lens (composable getter/setter).
```
lens(obj => obj.x, (obj, val) => ({ ...obj, x: val }))
```

#### `get(lens, obj) → value`
Get through lens.
```
get(lens, obj) → obj.x
```

#### `set(lens, obj, val) → obj`
Set through lens (immutable).
```
set(lens, obj, 5) → { ...obj, x: 5 }
```

#### `modify(lens, obj, fn) → obj`
Modify through lens (immutable).
```
modify(lens, obj, x => x + 1) → { ...obj, x: obj.x + 1 }
```

#### `compose(lens1, lens2) → lens`
Compose lenses for nested access.
```
compose(userLens, addressLens) → traverses user.address
```

## Holdout Scenarios
1. Simple get/set
2. Nested composition
3. Immutability
4. modify chains
5. Deep nesting
