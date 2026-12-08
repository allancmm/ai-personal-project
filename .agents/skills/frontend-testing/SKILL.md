---
name: frontend-testing
description: Frontend testing best practices for Vitest, Jest, and Testing Library.
---

# Frontend Testing Best Practices

A comprehensive guide for writing high-quality, maintainable frontend tests using Vitest, Jest, React Testing Library, and related tools.

If the component behavior, test target, or tooling is unclear, use the `askQuestions`/`ask_questions`/`AskUserQuestion` tool before prescribing test patterns.

---

## Core Principles

1. **Test behavior, not implementation** - Test what users see and interact with, not internal state or methods
2. **Keep tests clear and focused** - Each test should verify one logical behavior
3. **Prefer real implementations over mocks** - Mock only what you must (APIs, timers, third-party code)
4. **Write tests that are easy to maintain** - Clear naming, good organization, meaningful assertions
5. **Tests are production code** - Apply the same quality standards (with slightly more tolerance for duplication)

---

## Test Organization & Structure

### Separate Tests by Behavior

Split unrelated assertions into separate `test()` or `it()` blocks. This makes failures easier to diagnose.

```typescript
// ❌ Bad - testing multiple unrelated behaviors
test('component works ok', async () => {
  render(<SomeComponent />);
  // tests loading...
  // tests creating...
  // tests deleting...
});

// ✅ Good - separate tests for each behavior
test('displays loading state initially', () => { /* ... */ });
test('loads and displays data from API', async () => { /* ... */ });
test('creates item when form is submitted', async () => { /* ... */ });
test('deletes item when delete button is clicked', async () => { /* ... */ });
```

### Use Descriptive Test Names

Test names should describe the expected behavior, not implementation details.

```typescript
// ❌ Bad
test('useState works correctly', () => {});
test('handles click', () => {});

// ✅ Good  
test('counter displays initial value of 0', () => {});
test('increments count when plus button is clicked', () => {});
```

### Use `describe()` Blocks for Grouping

```typescript
describe('UserProfile', () => {
  describe('when user is logged in', () => {
    test('displays user name', () => {});
    test('shows logout button', () => {});
  });
  
  describe('when user is logged out', () => {
    test('displays login prompt', () => {});
  });
});
```

---

## Query Priority (React Testing Library / Vitest Browser Mode)

Use queries in this priority order—higher priority queries are more accessible and realistic:

| Priority | Query | Use Case |
|----------|-------|----------|
| 1 | `getByRole` | Buttons, headings, form elements, links |
| 2 | `getByLabelText` | Form inputs with labels |
| 3 | `getByPlaceholderText` | Inputs without visible labels |
| 4 | `getByText` | Non-interactive content |
| 5 | `getByDisplayValue` | Form elements with current values |
| 6 | `getByAltText` | Images |
| 7 | `getByTitle` | Elements with title attributes |
| 8 | `getByTestId` | **Last resort only** |

```typescript
// ❌ Avoid - getByTestId as first choice
const button = screen.getByTestId('submit-btn');
const input = screen.getByTestId('email-input');

// ✅ Prefer - semantic queries
const button = screen.getByRole('button', { name: 'Submit' });
const input = screen.getByLabelText('Email address');
const heading = screen.getByRole('heading', { name: 'Sign Up' });
```

**Note**: `getByRole` can be slower on components with many elements. Consider this for performance-critical tests.

---

## Mocking Best Practices

### Avoid Over-Mocking

Don't mock child components unless necessary. Test real implementations when possible.

```typescript
// ❌ Bad - mocking everything, testing nothing real
vi.mock('./Header', () => ({ Header: () => <div data-testid="header">Mocked</div> }));
vi.mock('./Sidebar', () => ({ Sidebar: () => <div data-testid="sidebar">Mocked</div> }));
vi.mock('./Footer', () => ({ Footer: () => <div data-testid="footer">Mocked</div> }));

test('dashboard renders correctly', () => {
  render(<Dashboard />);
  expect(screen.getByTestId('header')).toBeInTheDocument(); // Just testing mocks!
});

// ✅ Good - only mock external dependencies
vi.mock('./api/userService', () => ({
  fetchUserData: vi.fn().mockResolvedValue({ name: 'John Doe', email: 'john@example.com' }),
}));

test('dashboard displays user information after loading', async () => {
  render(<Dashboard />);
  expect(await screen.findByText('Welcome, John Doe')).toBeInTheDocument();
  expect(screen.getByText('john@example.com')).toBeInTheDocument();
});
```

### When to Mock

- API responses (use MSW or mock fetch)
- Errors (to test error handling)
- Third-party libraries/components
- Browser APIs not supported in test environment (Canvas, etc.)
- Code that is tested elsewhere and irrelevant to current test

### Use `spyOn` Over Full Module Mocks

```typescript
// ❌ Fragile - mocking entire module breaks when exports change
vi.mock('./userService', () => ({
  fetchUser: vi.fn().mockResolvedValue({ name: 'John' }),
  updateUser: vi.fn(),
  deleteUser: vi.fn(),
}));

// ✅ Better - use importActual to preserve other exports
vi.mock('./userService', async () => {
  const actual = await vi.importActual('./userService');
  return {
    ...actual,
    fetchUser: vi.fn().mockResolvedValue({ name: 'John' }),
  };
});

// ✅ Best - use spyOn for targeted mocking
beforeEach(() => {
  vi.spyOn(userService, 'fetchUser').mockResolvedValue({ name: 'John' });
});
```

### Don't Test Your Mocks

If your mock has complex `.mockImplementation()` logic, you're probably testing the mock, not the code.

```typescript
// ❌ Bad - reimplementing logic in mock
vi.spyOn(taxService, 'calculateTax').mockImplementation((price, region) => {
  const taxRates = { US: 0.08, UK: 0.2, CA: 0.13 };
  return price * (taxRates[region] || 0);
});

// ✅ Good - simple return values
vi.spyOn(taxService, 'calculateTax').mockReturnValue(8.0);

// Then test the actual service separately
test('tax service calculates US tax correctly', () => {
  expect(taxService.calculateTax(100, 'US')).toBe(8.0);
});
```

---

## What to Avoid

### Don't Test Implementation Details

```typescript
// ❌ Bad - testing hook internals
test('component uses useState correctly', () => {
  const { result } = renderHook(() => useState(0));
  expect(result.current[0]).toBe(0);
});

// ✅ Good - testing user-facing behavior
test('counter displays initial value of 0', () => {
  render(<Counter />);
  expect(screen.getByText('Count: 0')).toBeInTheDocument();
});
```

### Don't Test State Management Internals

```typescript
// ❌ Bad - testing Redux actions
test('dispatches correct action', () => {
  const store = createMockStore();
  render(<Provider store={store}><TodoList /></Provider>);
  userEvent.click(screen.getByRole('button', { name: 'Add Todo' }));
  expect(store.getActions()).toEqual([{ type: 'ADD_TODO', payload: 'New todo' }]);
});

// ✅ Good - testing what renders
test('adds new todo when button is clicked', () => {
  render(<Provider store={mockStore}><TodoList /></Provider>);
  userEvent.click(screen.getByRole('button', { name: 'Add Todo' }));
  expect(screen.getByText('New todo')).toBeInTheDocument();
});
```

### Don't Query or Assert by Class Names

```typescript
// ❌ Bad - implementation details
const button = container.querySelector('.submit-btn');
expect(button).toHaveClass('border-red-500');

// ✅ Good - semantic queries and meaningful assertions
const button = screen.getByRole('button', { name: 'Submit' });
expect(button).toBeVisible();
expect(button).toBeEnabled();
expect(button).toHaveAttribute('aria-pressed', 'false');
```

### Don't Use `.toBeDefined()` Alone

```typescript
// ❌ Bad - passes even with bugs (null, empty string, empty array)
test('user profile has data', () => {
  const user = getUserProfile();
  expect(user).toBeDefined();      // null is defined!
  expect(user.name).toBeDefined(); // '' is defined!
});

// ✅ Good - test actual values
test('user profile contains correct data', () => {
  const user = getUserProfile();
  expect(user.name).toBe('John Doe');
  expect(user.email).toBe('john@example.com');
});
```

### Don't Overuse Snapshots

Large snapshots are hard to review and easy to blindly update.

```typescript
// ❌ Bad - huge snapshot, unclear what matters
test('updates theme to dark mode', () => {
  updateTheme(mockUserId, 'dark');
  const userProfile = getUserProfile(mockUserId);
  expect(userProfile).toMatchInlineSnapshot(`{ /* 50 lines of data */ }`);
});

// ✅ Good - test only what matters
test('updates theme to dark mode', () => {
  updateTheme(mockUserId, 'dark');
  const userProfile = getUserProfile(mockUserId);
  expect(userProfile.preferences.theme).toBe('dark');
});
```

### Don't Use Conditionals in Tests

```typescript
// ❌ Bad - if result is falsy, expect never runs
test('it returns isSuccess', () => {
  const result = maybeReturnsSomething();
  if (result) {
    expect(result.isSuccess).toBe(true); // Never runs if result is undefined!
  }
});

// ✅ Good - always run assertions
test('it returns isSuccess', () => {
  const result = maybeReturnsSomething();
  expect(result!.isSuccess).toBe(true);
});
```

**Exception**: Simple conditionals in `.each()` tests are acceptable.

---

## Test Helpers & Fixtures

### Create Mock Data Factories

```typescript
interface User {
  id: string;
  name: string;
  email: string;
  isActive: boolean;
  preferences: { theme: 'light' | 'dark'; notifications: boolean };
}

export const createUser = (overrides?: Partial<User>): User => ({
  id: 'user-123',
  name: 'John Doe',
  email: 'john@example.com',
  isActive: true,
  preferences: { theme: 'light', notifications: true },
  ...overrides,
});

export const createInactiveUser = () => createUser({ isActive: false });
export const createAdminUser = () => createUser({ name: 'Admin', email: 'admin@example.com' });

// Usage - clear what matters for each test
test('shows inactive status for inactive users', () => {
  render(<UserProfile user={createInactiveUser()} />);
  expect(screen.getByText('Status: Inactive')).toBeInTheDocument();
});
```

### Create Render Helpers with Providers

```typescript
const renderWithProviders = (component: React.ReactElement, options?: {
  currentTheme?: 'light' | 'dark';
  currentUser?: User;
  featureFlags?: string[];
}) => {
  return render(component, {
    wrapper: ({ children }) => (
      <ThemeProvider currentTheme={options?.currentTheme ?? 'dark'}>
        <ReduxProvider>
          <FeatureFlagProvider enabled={options?.featureFlags}>
            <AuthProvider currentUser={options?.currentUser ?? mockUser}>
              {children}
            </AuthProvider>
          </FeatureFlagProvider>
        </ReduxProvider>
      </ThemeProvider>
    ),
  });
};

// Clean usage
renderWithProviders(<MyComponent />, { featureFlags: ['demo'], currentUser: adminUser });
```

### Use Unique Mock Values

```typescript
// ❌ Bad - generic values make debugging hard
const mockUser = { id: 'test-id', name: 'Test' };
const mockProduct = { id: 'test-id', name: 'Test' };

// ✅ Good - unique values for easy debugging
const mockUser = { id: 'user-john-123', name: 'Bart' };
const mockProduct = { id: 'product-laptop-456', name: 'Macbook Pro' };
```

---

## Async Testing

### Use `findBy` Over `waitFor` + `getBy`

```typescript
// ❌ Unnecessary
await waitFor(() => {
  expect(screen.getByText('Data loaded')).toBeInTheDocument();
});

// ✅ Better - findBy handles waiting automatically
expect(await screen.findByText('Data loaded')).toBeInTheDocument();
```

**Use `waitFor` for non-DOM assertions:**

```typescript
await waitFor(() => expect(window.fetch).toHaveBeenCalled());
await waitFor(() => expect(someFn).toHaveBeenCalled());
```

### Use Fake Timers

```typescript
// ❌ Bad - waiting in real time
await new Promise(resolve => setTimeout(resolve, 1000));

// ✅ Good - use fake timers
beforeEach(() => {
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
});

test('shows timeout message after 5 seconds', () => {
  render(<Component />);
  vi.advanceTimersByTime(5000);
  expect(screen.getByText('Timeout')).toBeInTheDocument();
});
```

### Use `userEvent` Over `fireEvent`

```typescript
// ❌ Less realistic
fireEvent.click(button);

// ✅ More realistic - simulates real user interaction
await userEvent.click(button);
```

`userEvent` triggers realistic event sequences (mousedown, focus, mouseup, click, etc.).

---

## Testing Edge Cases

### Test the Sad Path, Not Just Happy Path

```typescript
// ✅ Happy path
test('submits contact form successfully', async () => {
  render(<ContactForm />);
  // fill form, submit
  expect(await screen.findByText('Message sent successfully!')).toBeVisible();
});

// ✅ Sad path - equally important!
test('shows error when form submission fails', async () => {
  vi.mocked(fetch).mockRejectedValueOnce(new Error('Network error'));
  render(<ContactForm />);
  // fill form, submit
  expect(await screen.findByText('Failed to send message. Please try again.')).toBeVisible();
});
```

### Test Different Timezones

Date-related bugs often only appear in non-UTC timezones.

```typescript
// Set timezone for test
process.env.TZ = 'America/New_York';

// Or use libraries like timezone-mock
```

---

## Visibility Assertions

### Use `toBeVisible()` Over `toBeInTheDocument()`

```typescript
// ❌ Element might be hidden with display: none
expect(screen.getByText('Success')).toBeInTheDocument();

// ✅ Actually visible to users
expect(screen.getByText('Success')).toBeVisible();
```

**Note**: `toBeVisible()` works with inline styles and `hidden` attribute. For CSS-based hiding (classes), use Playwright, Cypress, or Vitest Browser Mode.

---

## Test Isolation

### Prevent Test Leakage

Each test should be independent and runnable in any order.

```typescript
// ✅ Clean up mocks between tests
beforeEach(() => {
  vi.clearAllMocks();
});

afterEach(() => {
  vi.restoreAllMocks();
});
```

Enable random test ordering in Vitest to catch leakage:

```typescript
// vitest.config.ts
export default defineConfig({
  test: {
    sequence: { shuffle: true },
  },
});
```

---

## API Mocking

### Always Mock HTTP Requests

Never make real API calls in unit tests.

```typescript
// Option 1: Mock fetch directly
vi.spyOn(global, 'fetch').mockResolvedValue({
  ok: true,
  json: async () => ({ data: 'mocked' }),
} as Response);

// Option 2: Use MSW (Mock Service Worker) - recommended for complex APIs
import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';

const server = setupServer(
  http.get('/api/user', () => HttpResponse.json({ name: 'John' })),
);

beforeAll(() => server.listen());
afterEach(() => server.resetHandlers());
afterAll(() => server.close());
```

---

## Additional Tips

### Explain Expected Values

```typescript
// ❌ Magic number - how did we get 16.4?
expect(calculateTaxInUsd(product, 'US')).toBe(16.4);

// ✅ Self-documenting
const basePrice = 100;
const taxRate = 0.164; // 16.4% CA tax rate
const expectedTax = basePrice * taxRate; // $16.40
expect(calculateTaxInUsd(product, 'CA')).toBe(expectedTax);
```

### Don't Calculate Expected Values with Implementation Code

```typescript
// ❌ Bad - using same function we're testing to calculate expected value
const expected = calculateTax(100, 'US');
expect(result).toBe(expected);

// ✅ Good - independent calculation or hardcoded known value
expect(result).toBe(16.4); // Known correct value for $100 at 16.4% tax
```

### Prioritize Fixing Flaky Tests

Flaky tests:
- Waste developer time
- May hide real bugs
- Train developers to ignore test failures
- Can mask other failing tests

Fix or delete flaky tests immediately.

### Add Comments When Helpful

```typescript
// ❌ Unclear
test('handles logic', () => {
  const result = calculateCost(5);
  expect(result).toBe(9);
});

// ✅ Clear intent
test('calculates total cost including tax and shipping', () => {
  const baseItemCost = 5;
  const expectedTotal = 9; // $5 base + $2 tax + $2 shipping
  
  const result = calculateCost(baseItemCost);
  expect(result).toBe(expectedTotal);
});
```

---

## Quick Reference: Do's and Don'ts

| ✅ Do | ❌ Don't |
|-------|---------|
| Test user-visible behavior | Test implementation details |
| Use semantic queries (`getByRole`, `getByLabelText`) | Default to `getByTestId` |
| Mock API calls | Make real HTTP requests |
| Use `userEvent` | Rely solely on `fireEvent` |
| Use `findBy` for async elements | Use `waitFor` + `getBy` unnecessarily |
| Test error states | Only test happy paths |
| Use fake timers | Wait in real time |
| Create focused, independent tests | Combine unrelated assertions |
| Use descriptive test names | Use vague names like "works correctly" |
| Clean up mocks between tests | Let state leak between tests |
