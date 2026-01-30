# HangGuard Scoring Guide

## Purpose

This guide provides concrete examples for applying severity and confidence scores consistently across different hang-risk scenarios.

---

## Severity Scoring (1-10)

### Critical (10)

**Guaranteed hang or deadlock in normal operation**

Example:

```python
# Missing await on critical async operation
async def process_request():
    result = fetch_data()  # ← Missing await - will return coroutine object
    return result.value    # ← AttributeError, but also blocks event loop
```

### High (7-9)

**Likely to cause production hangs or deadlocks**

Example 1 (Score: 9):

```python
# Infinite retry without any exit condition
async def fetch_with_retry():
    while True:  # ← No break condition
        try:
            return await api_call()
        except Exception:
            await asyncio.sleep(1)
```

Example 2 (Score: 8):

```python
# Retry loop without overall timeout
for attempt in range(10):
    response = await http_client.get(url, timeout=30)
    if response.ok:
        return response
    await asyncio.sleep(5)
# Total possible time: 10 × 35 seconds = 350 seconds
```

Example 3 (Score: 7):

```python
# Blocking I/O in async function
async def read_config():
    with open('config.json') as f:  # ← Blocking file I/O
        return json.load(f)
```

### Medium (4-6)

**Can cause hangs under specific conditions or load**

Example 1 (Score: 6):

```python
# Missing timeout on external API call
async def fetch_data():
    async with session.get(url) as response:  # ← No timeout
        return await response.json()
# Hangs if server never responds
```

Example 2 (Score: 5):

```python
# Lock without timeout
async def update_cache():
    await cache_lock.acquire()  # ← No timeout
    try:
        cache[key] = value
    finally:
        cache_lock.release()
# Can deadlock if exception occurs before acquire completes
```

Example 3 (Score: 4):

```python
# Synchronous sleep in async context
async def rate_limit():
    time.sleep(1)  # ← Should be asyncio.sleep()
    return await process()
# Blocks event loop for 1 second
```

### Low (1-3)

**Minor performance impact, unlikely to cause complete hang**

Example 1 (Score: 3):

```python
# Suboptimal async pattern
async def get_items():
    items = []
    for id in ids:
        item = await fetch_item(id)  # ← Sequential, should use gather
        items.append(item)
    return items
# Slow but won't hang
```

Example 2 (Score: 2):

```python
# Missing async context manager
async def query_db():
    conn = await db.connect()
    result = await conn.execute(query)
    await conn.close()  # ← Should use async with
    return result
# Resource leak risk, not immediate hang
```

Example 3 (Score: 1):

```python
# Unnecessary await
async def get_value():
    return await asyncio.sleep(0)  # ← Pointless but harmless
```

---

## Confidence Scoring (1-10)

### Certain (10)

**Definitive hang risk with no ambiguity**

Example:

```python
# Obvious missing await
async def main():
    task = asyncio.create_task(long_operation())
    return "done"  # ← Task never awaited, will be cancelled
```

Confidence: 10/10 - This is a documented Python async antipattern

### High (7-9)

**Strong evidence of hang risk with clear execution path**

Example (Score: 9):

```python
# Well-documented retry pattern issue
for i in range(MAX_RETRIES):
    try:
        return await api_call(timeout=5)
    except TimeoutError:
        await asyncio.sleep(1)
# No overall timeout, can take MAX_RETRIES × 6 seconds
```

Confidence: 9/10 - Clear pattern, well-understood behavior, minor uncertainty about MAX_RETRIES value

Example (Score: 7):

```python
# Lock usage without visible release
async def process():
    await lock.acquire()
    result = await compute()  # ← What if this raises?
    return result
```

Confidence: 7/10 - Likely missing finally block, but can't see full context

### Medium (4-6)

**Pattern matches known hang scenarios with some uncertainty**

Example (Score: 6):

```python
# Potential blocking call
async def load_data():
    data = requests.get(url)  # ← Might be intentional sync call
    return await process(data)
```

Confidence: 6/10 - Could be blocking, but might be in a thread pool executor

Example (Score: 5):

```python
# Unclear timeout configuration
async def fetch():
    return await client.get(url, timeout=TIMEOUT)
```

Confidence: 5/10 - Depends on TIMEOUT value, which we can't see

Example (Score: 4):

```python
# Possible race condition
async def update():
    value = await get_value()
    await asyncio.sleep(0.1)
    await set_value(value + 1)  # ← Might be fine if single-threaded
```

Confidence: 4/10 - Depends on concurrency model and usage pattern

### Low (1-3)

**Pattern detected but context is unclear or incomplete**

Example (Score: 3):

```python
# Incomplete code snippet
async def handler():
    result = await process()
    # ... rest of function not visible
```

Confidence: 3/10 - Can't assess without seeing full function

Example (Score: 2):

```python
# Ambiguous pattern
async def run():
    await task1()
    await task2()  # ← Sequential, but might be intentional
```

Confidence: 2/10 - Could be correct depending on requirements

Example (Score: 1):

```python
# Insufficient context
async def foo():
    return await bar()
```

Confidence: 1/10 - No information about what bar() does

---

## Scoring Decision Matrix

| Severity     | Confidence   | Action Priority                   | Example Scenario                            |
| ------------ | ------------ | --------------------------------- | ------------------------------------------- |
| High (8+)    | High (8+)    | **CRITICAL** - Block merge        | Infinite retry loop without timeout         |
| High (8+)    | Medium (4-7) | **HIGH** - Request changes        | Missing await, but unclear if critical path |
| High (8+)    | Low (1-3)    | **MEDIUM** - Flag for review      | Potential deadlock, need more context       |
| Medium (4-7) | High (8+)    | **HIGH** - Request changes        | Blocking I/O in async function              |
| Medium (4-7) | Medium (4-7) | **MEDIUM** - Suggest improvements | Missing timeout on non-critical call        |
| Medium (4-7) | Low (1-3)    | **LOW** - Advisory comment        | Possible issue, needs investigation         |
| Low (1-3)    | Any          | **LOW** - Optional suggestion     | Performance optimization opportunity        |

---

## Common Patterns Reference

### Async/Await Issues

- Missing `await`: Severity 9-10, Confidence 9-10
- Blocking call in async: Severity 7-8, Confidence 8-9
- Sync sleep in async: Severity 4-5, Confidence 9-10

### Timeout Issues

- No timeout on external call: Severity 6-7, Confidence 8-9
- No overall retry timeout: Severity 7-8, Confidence 8-9
- Insufficient timeout value: Severity 4-5, Confidence 5-7

### Lock/Resource Issues

- Lock without release: Severity 8-9, Confidence 8-9
- Lock without timeout: Severity 5-6, Confidence 7-8
- Resource leak: Severity 3-4, Confidence 6-8

### Retry Logic Issues

- Infinite retry: Severity 9-10, Confidence 9-10
- No backoff strategy: Severity 4-5, Confidence 7-8
- Unbounded retry duration: Severity 7-8, Confidence 8-9

---

## Calibration Examples

### Example 1: The Demo Scenario

```python
for attempt in range(5):
    async with self.session.get(url, timeout=5) as response:
        if response.status == 200:
            return await response.json()
        await asyncio.sleep(1)
raise APIError("Max retries exceeded")
```

**Severity: 8/10 (High)**

- Can cause production hangs under load
- Affects critical request handling path
- No overall timeout enforcement
- Cascading failure potential

**Confidence: 9/10 (High)**

- Well-documented pattern
- Clear execution flow
- Predictable behavior
- Minor uncertainty about production load characteristics

### Example 2: Ambiguous Case

```python
async def process_batch(items):
    results = []
    for item in items:
        result = await process_item(item)
        results.append(result)
    return results
```

**Severity: 3/10 (Low)**

- Suboptimal but won't hang
- Performance impact only
- No blocking behavior

**Confidence: 7/10 (High)**

- Clear sequential pattern
- Should use asyncio.gather() for concurrency
- But might be intentional for rate limiting

---

## Guidelines for Edge Cases

**When in doubt:**

1. Err on the side of higher severity if production impact is possible
2. Lower confidence if context is incomplete
3. Explain uncertainty in the report
4. Suggest what additional context would help

**Never:**

- Give high confidence to speculative issues
- Assign critical severity without clear evidence
- Fabricate issues to meet quotas
- Ignore obvious problems to avoid false positives

**Always:**

- Explain your reasoning
- Reference specific code lines
- Consider production context
- Provide actionable recommendations
