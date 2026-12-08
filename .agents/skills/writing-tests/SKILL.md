---
name: writing-tests
description: "How we write tests: what a good test asserts, where it tests, what to mock, and how to keep it deterministic. Use before writing, changing, reviewing or fixing a flaky test."
---

# Writing tests

A test earns its place when it guards behavior users or callers depend on and fails on a real regression. Write it as a specification: "user can check out with a valid cart" names a capability, and it survives any refactor that keeps that capability.

## Test at the public interface

Test through the public interface (the exported function, the HTTP route, the rendered screen). The code behind it can change entirely; the test stays the same.

A good test:

- Asserts behavior users or callers care about
- Uses the public API only
- Survives internal refactors
- Describes what happens, not how
- Makes one logical assertion

```ts
test('user can check out with a valid cart', async () => {
  const cart = createCart();
  cart.add(product);
  const result = await checkout(cart, paymentMethod);
  expect(result.status).toBe('confirmed');
});
```

## Take expected values from an independent source

Expected values come from a known-good literal, a worked example or the spec. A **tautological** test recomputes the expected value the way the code does (a constant asserted equal to itself, a snapshot built by hand the same way, `expect(add(a, b)).toBe(a + b)`), so it passes by construction and never disagrees with the code.

```ts
// Tautological: passes whatever calculateTotal does
const items = [{ price: 10 }, { price: 5 }];
const expected = items.reduce((sum, item) => sum + item.price, 0);
expect(calculateTotal(items)).toBe(expected);

// Good: an independent, known literal
expect(calculateTotal([{ price: 10 }, { price: 5 }])).toBe(15);
```

## Verify through the interface

An **implementation-coupled** test mocks internal collaborators, tests private functions, asserts call counts or order, or verifies through a side channel, such as querying the database when the interface can read the data back. The tell: it breaks on a refactor that keeps behavior.

```ts
// Coupled: asserts the call, not the outcome
test('checkout calls paymentService.process', async () => {
  const process = vi.spyOn(paymentService, 'process');
  await checkout(cart, paymentMethod);
  expect(process).toHaveBeenCalledWith(cart.total);
});

// Coupled: reads the table instead of using the interface
test('createUser saves to the database', async () => {
  await createUser({ name: 'Alice' });
  const row = await db.query.users.findFirst({ where: eq(users.name, 'Alice') });
  expect(row).toBeDefined();
});

// Good: verifies through the interface
test('a created user can be retrieved', async () => {
  const user = await createUser({ name: 'Alice' });
  const retrieved = await getUser(user.id);
  expect(retrieved.name).toBe('Alice');
});
```

## Mock only at system boundaries

Mock what the codebase does not own:

- External APIs (payments, email, AI providers)
- Time and randomness
- The database or file system, only when a test database or real files are impractical

Every module and collaborator the codebase owns runs for real.

## Keep tests deterministic

A test passes or fails on the code alone, never on when, where or in what order it runs. A test that passes today and fails tomorrow with no code change is a bug in the test.

- **Pin the clock** in every suite whose code reads `new Date()` or `Date.now()`: `vi.setSystemTime(new Date('2026-03-10T12:00:00Z'))` or `vi.useFakeTimers({ now })` in Vitest. Fake timers alone do not pin the date.
- **Derive dates from the pinned clock** (`addDays(now, 3)`). A hard-coded real date on a real clock drifts into the past, and an "upcoming event" fixture becomes a past one.
- **Fix the time zone and locale** for date formatting, and keep fixture timestamps away from midnight UTC, where they render as another day elsewhere.
- **Assert the exact expected string**, not a loose matcher like `/^Approved Sep/` that still depends on the real date.
- **Wait on conditions, not time**: fake timers, `findBy*` or `waitFor` in Vitest. Leave out sleeps.
- **Isolate state**: reset stores, mocks and module state between tests, so each test passes alone and in any order.
- **Seed or stub randomness** (`Math.random`, generated IDs, faker) before asserting on it.
- **Sort before asserting on order**, unless the code guarantees one (an `ORDER BY`, a sorted API).
- **Generate unique values** (emails, slugs, external IDs) per test, and scope assertions to the rows the test created.
- **Stay off the network**: mock external services, and set up every env var, port and file the test reads.

## Coverage

Use coverage to find untested user-facing behavior, never as a target. Leave uncovered the code no user or caller depends on.
