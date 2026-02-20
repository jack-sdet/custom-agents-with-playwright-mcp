# Agent Instructions for Test Automation

## Before Starting ANY Work

1. **Read these instructions completely**
2. **Confirm understanding with user**
3. **Check existing files and methods** (see Pre-flight Checks below)
4. **Follow steps exactly as documented**

---

## Pre-flight Checks

### Before Creating Any File
```
1. List directory: list_dir(test_project/pages/)
2. List directory: list_dir(test_project/tests/)
3. Check if target file exists
4. If exists, read file to understand current state
5. Decide: Create new OR Update existing
```

### Before Adding Methods to Page Objects
```
1. Read the existing page object file
2. Check if method already exists
3. If exists, skip or update
4. If not exists, add method
```

### File Existence Rules
| Scenario | Action |
|----------|--------|
| File doesn't exist | Create new file |
| File exists, empty | Overwrite with new content |
| File exists with content | Read first, then merge/update |
| Method exists in file | Skip adding duplicate |
| Method missing in file | Add method only |

---

## Workflow: Create Automation Test from Test Steps

### Pre-requisites
- Use existing `test_project/` folder - DO NOT create new folders
- Existing structure:
  ```
  test_project/
  ├── pages/
  │   └── __init__.py
  ├── tests/
  │   └── __init__.py
  ├── conftest.py
  └── pytest.ini
  ```

### Step-by-Step Process

#### Step 1: Launch Browser
```
Tool: browser_launch
Parameters: browser=chromium, headless=false
```

#### Step 2: Navigate to Login Page
```
Tool: browser_navigate
Parameters: url=<from test steps>
```

#### Step 3: Generate Login Page Object
```
Tool: generate_page_object
Parameters: 
  - page_name=login
  - output_path=c:\Users\jmilante\MCP-Template\test_project\pages
```

#### Step 4: Login to Application
```
Tool: browser_fill (username)
Tool: browser_fill (password)
Tool: browser_click (login button)
```

#### Step 5: Generate Products/Main Page Object
```
Tool: generate_page_object
Parameters:
  - page_name=products (or appropriate name)
  - output_path=c:\Users\jmilante\MCP-Template\test_project\pages
```

#### Step 6: Perform Test Actions (varies by test)
- Navigate through the application
- Use browser_click, browser_fill as needed
- Generate page objects for each unique page visited

#### Step 7: Generate Additional Page Objects
For each page visited, generate page object before leaving:
```
Tool: generate_page_object
Parameters:
  - page_name=<page_name>
  - output_path=c:\Users\jmilante\MCP-Template\test_project\pages
```

#### Step 8: Close Browser
```
Tool: browser_close
```

#### Step 9: Create base_page.py
Create `test_project/pages/base_page.py` with standard content.

#### Step 10: Fix Generated Page Objects
**IMPORTANT: Check existing methods before adding**

1. Read the generated file completely
2. Check if methods already exist (e.g., `login()`, `click_shopping_cart()`)
3. Only add methods that are missing

The generated page objects have syntax issues. Fix:
1. Escape quotes in text locators: `text="Twitter"` → `text=Twitter`
2. Add missing methods (login, click_shopping_cart, etc.) - **only if not present**
3. Add cart verification methods to cart_page.py - **only if not present**

#### Step 11: Create Test File
Create `test_project/tests/test_<name>.py` with:
- Docstring with all test steps
- Page object imports
- Test class with test method
- All assertions matching expected results

#### Step 12: Run Test
```
pytest tests/test_<name>.py -v
```

---

## Rules - DO NOT VIOLATE

### Folder Structure
- ❌ DO NOT use `scaffold_project` tool - it creates nested folders
- ❌ DO NOT create folders outside `test_project/`
- ❌ DO NOT create `saucedemo_tests/` or similar
- ✅ USE existing `test_project/pages/` for page objects
- ✅ USE existing `test_project/tests/` for test files

### File Naming
- Page objects: `<name>_page.py` (e.g., `login_page.py`)
- Test files: `test_<name>.py` (e.g., `test_add_to_cart.py`)
- Base page: `base_page.py`

### Code Fixes Required
After `generate_page_object`, always fix:
1. Quote escaping in locators
2. Missing action methods
3. Missing verification methods

### Test File Structure
```python
"""
Test: <Test Name>
<Description>

Test Steps:
1. <Step 1> - <Expected Result>
2. <Step 2> - <Expected Result>
...
"""

import pytest
from playwright.sync_api import Page, expect
from pages.<page>_page import <Page>Page

class Test<Name>:
    def test_<method_name>(self, page: Page):
        # Initialize page objects
        # Execute steps with comments
        # Assert expected results
```

---

## Expected Final Output

```
test_project/
├── pages/
│   ├── __init__.py
│   ├── base_page.py         # Created
│   ├── login_page.py        # Generated + Fixed
│   ├── products_page.py     # Generated + Fixed
│   └── cart_page.py         # Generated + Fixed
├── tests/
│   ├── __init__.py
│   └── test_add_to_cart.py  # Created
├── conftest.py
└── pytest.ini
```

---

## Checklist Before Completion

- [ ] Pre-flight checks performed (listed existing files)
- [ ] All page objects in `test_project/pages/`
- [ ] Test file in `test_project/tests/`
- [ ] No duplicate methods added
- [ ] No syntax errors in any file
- [ ] Test runs and passes
- [ ] No nested or extra folders created
