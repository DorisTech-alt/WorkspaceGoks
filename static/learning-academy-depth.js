// Lesson depth content for the Goks Learning Academy.
// Generated from authored course data; keys match course ids and exact lesson titles in learning-academy.js.
// Structure per lesson: deepDive (paragraphs), steps, examples (2 worked examples),
// pitfalls, stretch (task/hint/solution), interview Q&A, and optional walkthrough/figure.
// Asset image paths are relative to static/assets/ (academy/ screenshots, design/ photos).
window.GoksLessonDepth = 
{
 "python": {
  "What Python is and how programs run": {
   "deepDive": [
    "Python is a general-purpose programming language built around readable syntax. A program is just a text file of instructions: you give values names, make decisions, repeat work and group steps into functions. When you run the file, an interpreter such as CPython reads the source, checks the syntax, compiles it to bytecode and then executes the bytecode one step at a time. This is why Python is called an interpreted language: you can run and test a file quickly without a separate manual build step.",
    "That speed is useful, but a program still has rules. Syntax errors stop the file before any code runs; runtime errors such as dividing by zero or reading a missing file happen while the program is running. Professional developers read the traceback from the bottom upward to find the failing line, then work backward to the cause. This Goks Academy runner also shows an important habit: untrusted student code should run in an isolated environment with resource limits rather than directly inside the main application."
   ],
   "steps": [
    "Write a small goal in plain English, for example: print a greeting for three names.",
    "Save the instructions in a .py file and use indentation to show which lines belong together.",
    "Run the file with the Python interpreter and compare the actual output with the expected output.",
    "If something fails, read the last line of the traceback first, then check the line and values mentioned above it."
   ],
   "examples": [
    {
     "title": "Your first program and a variable",
     "code": "name = \"Ada\"\nprint(\"Hello, world!\")\nprint(f\"Welcome, {name}.\")",
     "output": "Hello, world!\nWelcome, Ada.",
     "note": "The f-string replaces {name} with its current value. print writes text to standard output; it does not send the value to another part of the program."
    },
    {
     "title": "Reading an error instead of guessing",
     "code": "price = 120\nquantity = 4\nprint(\"Total:\", price * quantity)\nprint(\"Average:\", price / 0)",
     "output": "Total: 480\nTraceback (most recent call last):\n  File \"example.py\", line 4, in <module>\n    print(\"Average:\", price / 0)\nZeroDivisionError: division by zero",
     "note": "The first line ran, so the program reached line 4. The exception name and message tell you exactly what went wrong; later lines did not run."
    }
   ],
   "walkthrough": {
    "image": "academy/code-python-isolation.webp",
    "title": "How Goks isolates Python practice",
    "source": "academy_python.py",
    "lines": "126–140",
    "alt": "Real Goks code from academy_python.py lines 126 to 140 showing Docker network, read-only, capability and resource limits.",
    "caption": "Real code from this repository. The Academy does not execute student code inside the main app.",
    "credit": "",
    "points": [
     "A unique container name and --rm keep each run disposable.",
     "--network none and --read-only prevent internet access and changes to the container filesystem.",
     "Dropping Linux capabilities and setting resource limits reduce the damage a bad program can do.",
     "The lesson for your own programs is the same: run risky or experimental code in a controlled environment and inspect errors."
    ]
   },
   "pitfalls": [
    "Running code in your head instead of running it: small typing mistakes, such as a missing quote, are found fastest by the interpreter.",
    "Reading only the first line of a traceback. The useful message is usually the last line, and the line number points to where execution stopped.",
    "Assuming print changes a variable. print only displays a value; returning or assigning is what lets the rest of the program use it."
   ],
   "stretch": {
    "task": "Write a program that stores a city and a temperature in Celsius, converts the temperature to Fahrenheit, and prints one sentence containing both values rounded to one decimal place. Run it with 25 °C and check the result by hand.",
    "hint": "The formula is Fahrenheit = Celsius * 9 / 5 + 32. Use round(value, 1) and an f-string.",
    "solution": "city = \"Lagos\"\ncelsius = 25\nfahrenheit = celsius * 9 / 5 + 32\nprint(f\"{city}: {celsius} °C is {round(fahrenheit, 1)} °F\")\n\n# Output: Lagos: 25 °C is 77.0 °F\n# The calculation is 25 * 9 / 5 + 32 = 45 + 32 = 77."
   },
   "interview": [
    {
     "q": "What is the difference between compiled and interpreted languages?",
     "a": "A compiled language is translated ahead of time into machine code or another executable form, while an interpreted language is executed by an interpreter that reads and runs the program. The boundary is not absolute: Python compiles source to bytecode and then the interpreter executes that bytecode. The practical difference is usually the development feedback loop and how errors are discovered."
    },
    {
     "q": "What happens when a Python script has a syntax error?",
     "a": "Python parses the whole file before executing it. A syntax error is raised during parsing, so none of the statements in that file run. A runtime error happens later, after the program has started, so earlier statements may already have changed state or printed output."
    },
    {
     "q": "Why run untrusted Python code in a container?",
     "a": "A container can limit network access, filesystem changes, capabilities, memory, CPU and time. It makes an accidental or malicious program much less able to read private files or damage the host. Containers are not a complete security boundary by themselves, so production runners also need least privilege, patched images and monitoring."
    }
   ]
  },
  "Variables and data types": {
   "deepDive": [
    "A variable is a readable name bound to a value. Python is dynamically typed: the value carries its type, and the name can later point to a value of another type. The core built-in types include int for whole numbers, float for decimal numbers, str for text, bool for True or False, and NoneType for the single value None. Collections such as list, tuple, set and dict store multiple values and each has different rules for order, duplicates and changeability.",
    "Understanding mutability prevents a whole family of bugs. Immutable values such as integers, strings and tuples cannot be changed in place; operations produce a new value. Mutable values such as lists and dictionaries can be changed after creation, and two names can point to the same object. Use type(value) or isinstance(value, SomeType) to inspect a type, and convert deliberately with int(), float(), str() or bool() rather than hoping Python will guess."
   ],
   "steps": [
    "Choose a descriptive variable name such as total_price or customer_count instead of x or data.",
    "Decide what kind of value it holds, then create it with a clear literal or conversion.",
    "Use type inspection and small print statements while learning to confirm what a value actually is.",
    "When copying a collection, decide whether you want a second reference or an independent copy."
   ],
   "examples": [
    {
     "title": "Core types and a calculation",
     "code": "quantity = 3          # int\nprice = 12.5          # float\nproduct = \"notebook\"  # str\nin_stock = True       # bool\ntotal = quantity * price\nprint(product, quantity, total)\nprint(type(quantity).__name__, type(total).__name__, type(in_stock).__name__)",
     "output": "notebook 3 37.5\nint float bool",
     "note": "Multiplying an int and a float produces a float. Comments explain intent but do not affect execution."
    },
    {
     "title": "Conversion and a mutable list",
     "code": "scores = [70, 85]\nname = str(42)\nscores.append(90)\nprint(name, type(name).__name__)\nprint(scores, len(scores))\nprint(int(\"18\") + 2)",
     "output": "42 str\n[70, 85, 90] 3\n20",
     "note": "str(42) creates text; int(\"18\") converts numeric text back to a number. append changes the list in place, which is why the original list now has three items."
    }
   ],
   "pitfalls": [
    "Mixing text and numbers by accident. \"10\" + 5 raises TypeError; convert first and handle bad input with a clear error message.",
    "Assuming a list assignment makes a copy. other = items gives another name for the same list; use items.copy() or list(items) for an independent shallow copy.",
    "Using a misleading name such as list = [1, 2] or str = \"hello\". That shadows the built-in function and causes confusing errors later."
   ],
   "stretch": {
    "task": "A shop sells pens at 1.75 each. Create variables for the item name, unit price and quantity, calculate the subtotal, convert the quantity to text for a receipt line, and print a receipt with the final total rounded to two decimal places.",
    "hint": "Use round(subtotal, 2), str(quantity) and an f-string with :.2f formatting for money.",
    "solution": "item = \"Pens\"\nunit_price = 1.75\nquantity = 6\nsubtotal = unit_price * quantity\nreceipt_line = item + \" x \" + str(quantity)\nprint(receipt_line)\nprint(f\"Total: ${subtotal:.2f}\")\n\n# Output:\n# Pens x 6\n# Total: $10.50"
   },
   "interview": [
    {
     "q": "What does immutable mean in Python?",
     "a": "An immutable object cannot be changed after it is created. Strings, numbers and tuples are immutable. Reassigning a variable to a modified string creates a new string and rebinds the name; it does not edit the old object. Lists and dictionaries are mutable and can be changed in place."
    },
    {
     "q": "Why does Python have separate int and float types?",
     "a": "Integers represent exact whole numbers, while floats represent approximate real numbers with a limited number of binary precision bits. That matters for money and exact arithmetic: floating-point calculations such as 0.1 + 0.2 can produce a tiny representation error. Use integers for the smallest currency unit or a decimal type such as decimal.Decimal when exact decimal arithmetic is required."
    },
    {
     "q": "What is the difference between None and an empty value?",
     "a": "None is a special singleton that usually means 'no value yet' or 'not provided'. An empty string, empty list or zero is a real value with a known type. Confusing None with falsy values can hide bugs, so compare explicitly with 'is None' when None is meaningful."
    }
   ]
  },
  "Conditions and loops": {
   "deepDive": [
    "Programs make decisions with boolean conditions and repeat work with loops. A condition is any expression that Python evaluates as truthy or falsy, and comparisons such as ==, !=, < and >= produce booleans. if, elif and else choose one branch; for loops visit each item in an iterable such as a list or a range; while loops continue until a condition becomes false. Clear indentation defines the block that belongs to each branch or loop.",
    "Good control flow is about making the intent easy to read and the loop guaranteed to end. Prefer direct iteration over manual counter indexes, use range() when you need a sequence of numbers, and make the stopping condition obvious. Accumulator variables, such as total = 0 before a loop and total += value inside it, are a common pattern. break exits a loop early and continue jumps to the next item, but using them sparingly keeps behaviour predictable."
   ],
   "steps": [
    "Write the condition as a question that can be answered True or False, using parentheses when the logic is complex.",
    "Choose if/elif/else when exactly one branch should run, and avoid overlapping conditions that hide an impossible state.",
    "When a loop updates a value, initialise that value before the loop and decide what should happen if the input is empty.",
    "Test boundary cases: the smallest, largest and empty inputs, and make sure every while loop changes the variable in its condition."
   ],
   "examples": [
    {
     "title": "Branching on a score",
     "code": "score = 78\nif score >= 90:\n    grade = \"A\"\nelif score >= 80:\n    grade = \"B\"\nelif score >= 70:\n    grade = \"C\"\nelse:\n    grade = \"Needs practice\"\nprint(score, grade)",
     "output": "78 C",
     "note": "Python tests branches from top to bottom and stops at the first true condition. Order matters: checking score >= 70 before score >= 80 would give the wrong grade."
    },
    {
     "title": "A for loop with an accumulator",
     "code": "prices = [12, 8, 25, 5]\ntotal = 0\nfor price in prices:\n    total += price\nprint(\"Items:\", len(prices))\nprint(\"Total:\", total)\nprint(\"Average:\", total / len(prices))",
     "output": "Items: 4\nTotal: 50\nAverage: 12.5",
     "note": "total starts at zero before the loop. Each iteration adds one price, so after the loop total contains the sum. Dividing by len(prices) is safe here because the list is not empty."
    }
   ],
   "pitfalls": [
    "Using = instead of == in a condition. Assignments change values; comparisons produce True or False.",
    "Writing a while loop whose condition never changes, which creates an infinite loop. Update the condition variable inside the loop or use a clear stopping condition.",
    "Forgetting indentation or putting a line outside the loop by mistake, so it runs once instead of for every item."
   ],
   "stretch": {
    "task": "Write a program that loops from 1 to 30. Print 'Fizz' when a number is divisible by 3, 'Buzz' when divisible by 5, 'FizzBuzz' when divisible by both, and the number otherwise. Check the first 15 numbers by hand.",
    "hint": "Check divisibility with the % remainder operator. Test both 3 and 5 before testing them separately.",
    "solution": "for number in range(1, 31):\n    if number % 3 == 0 and number % 5 == 0:\n        print(\"FizzBuzz\")\n    elif number % 3 == 0:\n        print(\"Fizz\")\n    elif number % 5 == 0:\n        print(\"Buzz\")\n    else:\n        print(number)\n\n# 1, 2, Fizz, 4, Buzz, Fizz, 7, 8, Fizz, Buzz, 11, Fizz, 13, 14, FizzBuzz"
   },
   "interview": [
    {
     "q": "When would you use a while loop instead of a for loop?",
     "a": "Use a for loop when you know the collection or range you want to visit. Use a while loop when the number of iterations depends on a condition that changes during the loop, such as reading until a sentinel value or retrying while attempts remain. Always make sure the condition can become false."
    },
    {
     "q": "What is the difference between break and continue?",
     "a": "break exits the innermost loop immediately. continue skips the rest of the current iteration and moves to the next item or condition check. They are useful for early exits, but excessive use can make control flow hard to follow; a clear helper function or explicit flag is often easier to test."
    },
    {
     "q": "How do truthy and falsy values work in Python?",
     "a": "Conditions do not require a strict boolean. Values such as 0, 0.0, '', [], {}, None and False are falsy; most other values are truthy. That is convenient, but checking 'if items:' is clearer than comparing len(items) > 0, while checking 'if value is None:' is better when None has a distinct meaning from empty."
    }
   ]
  },
  "Functions and return values": {
   "deepDive": [
    "A function is a named block of code that performs one job and can be called repeatedly. Parameters are the placeholder names in the definition; arguments are the actual values passed at the call site. A function can read global values, but relying mostly on explicit inputs and outputs makes it easier to test, reuse and reason about. Python functions are objects too, so they can be passed to other functions, stored in lists and returned from functions.",
    "The most important distinction for beginners is between return and print. print displays a value and then evaluates to None; return hands a value back to the caller and ends the function immediately. If execution reaches the end without a return statement, the function returns None. A function can return several values as a tuple, which the caller can unpack. Use short functions with one clear responsibility, meaningful names, and docstrings that state what the function expects and what it returns."
   ],
   "steps": [
    "Name the function after the action it performs and list the inputs it truly needs as parameters.",
    "Write a one-sentence docstring saying what is returned, including edge cases such as empty input.",
    "Implement the smallest correct logic and use return to send the result to the caller.",
    "Test the function with normal, boundary and invalid inputs, calling it directly instead of relying only on printed output."
   ],
   "examples": [
    {
     "title": "Parameters, return and reuse",
     "code": "def rectangle_area(width, height):\n    \"\"\"Return the area of a rectangle, or 0 for invalid sizes.\"\"\"\n    if width < 0 or height < 0:\n        return 0\n    return width * height\n\nprint(rectangle_area(4, 5))\nprint(rectangle_area(-2, 5))\narea = rectangle_area(3, 7)\nprint(\"Stored answer:\", area + 1)",
     "output": "20\n0\nStored answer: 22",
     "note": "The returned value can be printed, stored in a variable or used in another calculation. The early return handles invalid input before the main formula runs."
    },
    {
     "title": "Return versus print",
     "code": "def double_print(x):\n    print(x * 2)\n\ndef double_return(x):\n    return x * 2\n\nfirst = double_print(5)\nsecond = double_return(5)\nprint(\"first is\", first)\nprint(\"second is\", second)",
     "output": "10\nfirst is None\nsecond is 10",
     "note": "double_print displays 10 but gives None back. double_return gives 10 back, which is why it can be stored in second and reused."
    }
   ],
   "pitfalls": [
    "Using print inside a calculation function and expecting the caller to receive a number. Return the result; let the caller decide whether to display or store it.",
    "Putting code after a return statement that can never run. Python will not execute it, and linters can warn you about unreachable code.",
    "Using a mutable default argument such as items=[] and appending to it. The same list is reused across calls; use items=None and create a new list inside the function instead."
   ],
   "stretch": {
    "task": "Write a function called safe_divide(a, b) that returns the division result, or returns None when b is zero. Call it twice with valid and invalid inputs and show how the caller can handle both cases without crashing.",
    "hint": "Check b == 0 before dividing. The caller can use if result is None to branch without using exceptions.",
    "solution": "def safe_divide(a, b):\n    if b == 0:\n        return None\n    return a / b\n\nprint(safe_divide(10, 2))\nresult = safe_divide(5, 0)\nif result is None:\n    print(\"Cannot divide by zero\")\nelse:\n    print(result)\n\n# Output:\n# 5.0\n# Cannot divide by zero"
   },
   "interview": [
    {
     "q": "What is the difference between parameters and arguments?",
     "a": "Parameters are the variable names written in the function definition, such as width and height. Arguments are the concrete values supplied when the function is called, such as 4 and 5. Python binds each argument to the matching parameter when the call runs."
    },
    {
     "q": "What does a Python function return if there is no return statement?",
     "a": "It returns None. None is also returned by a bare return statement. A function that only prints has a side effect and still returns None."
    },
    {
     "q": "What is a pure function and why is it useful?",
     "a": "A pure function's output depends only on its arguments and it does not change external state such as changing a list, writing a file or printing. Pure functions are easier to reason about because the same inputs always give the same output. They are also easier to test in isolation and to reuse in loops, pipelines and user interfaces."
    }
   ]
  }
 },
 "html": {
  "What HTML does": {
   "deepDive": [
    "HTML (HyperText Markup Language) describes the meaning and structure of a web page. The browser reads the markup and builds a tree of elements called the DOM (Document Object Model). Each element has a tag name, optional attributes and children. HTML is not a programming language: it does not make decisions or repeat work, but it tells the browser what a heading, paragraph, navigation area, image, form or button is. CSS then changes appearance and JavaScript can respond to events.",
    "Use the right element for the job. A heading should be an h1 to h6, not a bold paragraph; navigation should be inside nav; the main content belongs in main. This is called semantic HTML. It helps screen readers, keyboard users, search engines and future maintainers understand the page. Elements must also be nested correctly: a paragraph cannot contain a div or another block-level section, and every interactive control needs a clear label."
   ],
   "steps": [
    "Start with the page outline: one h1, then section headings in order without skipping levels.",
    "Choose elements that describe meaning and behaviour, such as header, nav, main, article, section and footer.",
    "Add required attributes such as href on links, src and alt on images, and type on buttons.",
    "Open the page in a browser and inspect the DOM and keyboard tab order to check that the structure matches your intent."
   ],
   "examples": [
    {
     "title": "A small semantic page",
     "code": "<!doctype html>\n<html lang=\"en\">\n<head>\n  <meta charset=\"utf-8\">\n  <title>Weekend market</title>\n</head>\n<body>\n  <header><h1>Weekend market</h1></header>\n  <main>\n    <article>\n      <h2>Fresh produce</h2>\n      <p>Local farms bring fruit and vegetables every Saturday.</p>\n    </article>\n  </main>\n</body>\n</html>",
     "output": "Document outline:\n- h1: Weekend market\n  - h2: Fresh produce\n    - paragraph: Local farms bring fruit and vegetables every Saturday.",
     "note": "The browser displays the headings and paragraph visually, while assistive technology can also announce the page language, main landmark and heading hierarchy."
    },
    {
     "title": "Attributes change meaning and behaviour",
     "code": "<p>\n  Read the <a href=\"/guide.html\" title=\"Open the market guide\">market guide</a>\n  or jump to <a href=\"#stalls\">the stalls list</a>.\n</p>\n<h2 id=\"stalls\">Stalls</h2>",
     "output": "Rendered paragraph with two links:\n- \"market guide\" navigates to /guide.html\n- \"the stalls list\" scrolls to the element with id=\"stalls\"",
     "note": "href is the destination; the fragment #stalls matches the id on the heading. The link text explains the destination, which is much better than 'click here'."
    }
   ],
   "pitfalls": [
    "Using div elements for everything. A div has no meaning; headings, paragraphs, lists, nav and main give structure to browsers and assistive technology.",
    "Skipping form labels or writing placeholder-only inputs. Placeholders disappear while typing and are not a reliable label; use a real label connected to the input id.",
    "Leaving img elements without meaningful alt text. Decorative images can use alt=\"\", but informative images need a concise description of what they communicate."
   ],
   "stretch": {
    "task": "Build a small 'About me' page with a header, main section, h1, two paragraphs, an unordered list of three skills and a footer with a link to an email address. Check that the heading levels and landmarks make sense without CSS.",
    "hint": "Use header, main, section, footer, ul/li and an anchor with href=\"mailto:you@example.com\".",
    "solution": "<!doctype html>\n<html lang=\"en\">\n<head><meta charset=\"utf-8\"><title>About me</title></head>\n<body>\n  <header><h1>Ada Nwosu</h1></header>\n  <main>\n    <section>\n      <h2>What I do</h2>\n      <p>I build accessible web pages and learn data skills.</p>\n      <ul>\n        <li>HTML and CSS</li>\n        <li>Python</li>\n        <li>Clear documentation</li>\n      </ul>\n    </section>\n  </main>\n  <footer><a href=\"mailto:ada@example.com\">Email Ada</a></footer>\n</body>\n</html>"
   },
   "interview": [
    {
     "q": "What is the DOM?",
     "a": "The DOM, or Document Object Model, is the browser's live tree representation of the HTML document. Each element, text node and attribute becomes part of that tree. CSS selects nodes to style and JavaScript can read or modify them. The DOM is not identical to the HTML source: the browser may correct invalid markup and scripts may change nodes after loading."
    },
    {
     "q": "Why is semantic HTML important?",
     "a": "Semantic elements describe purpose, which helps screen readers and keyboard users navigate landmarks and headings. It also helps search engines, browser features and other developers understand the page. Good semantics make CSS and JavaScript less brittle because selectors and behaviours can target meaningful elements instead of anonymous containers."
    },
    {
     "q": "What is the difference between an id and a class?",
     "a": "An id must be unique in a document and is used for a specific element or fragment target. A class can be shared by many elements and is the normal way to group elements for styling or scripting. Overusing ids makes CSS hard to reuse, while unique ids are still useful for label-for relationships and aria references."
    }
   ]
  },
  "Links, images and lists": {
   "deepDive": [
    "Links are the original hypertext feature of the web. An anchor element uses href to point to another page, a file, an email address, a phone number or a fragment inside the current page. Relative URLs resolve against the current document, so understanding your folder structure matters. Use descriptive link text because screen reader users often jump between links out of context; 'Download the report' is clearer than 'click here'.",
    "Images use the img element with src and alt. The alt attribute is not a tooltip: it is the text alternative used when the image fails to load or when a screen reader describes it. For informative images, describe the information the image conveys; for purely decorative images, use alt=\"\". Setting width and height helps the browser reserve space and avoid layout shifts. Lists come in unordered (ul), ordered (ol) and description (dl) forms. Use them for actual lists rather than fake bullet characters."
   ],
   "steps": [
    "For a link, confirm the destination path, choose text that describes the result, and consider whether it should open in a new tab only when justified.",
    "For an image, decide its purpose, write concise alt text that captures that purpose, and supply width and height when known.",
    "For a list, choose ul for unordered items, ol for a sequence and dl for term/description pairs.",
    "Test the page with images blocked and by tabbing through each link to check focus visibility and reading order."
   ],
   "examples": [
    {
     "title": "Navigation, image and list",
     "code": "<nav aria-label=\"Site sections\">\n  <a href=\"/stories.html\">Stories</a>\n  <a href=\"#gallery\">Gallery</a>\n</nav>\n<main id=\"gallery\">\n  <h1>Market colours</h1>\n  <img src=\"/images/cloth.webp\" alt=\"Folded blue and orange cloth on a market stall\" width=\"640\" height=\"420\">\n  <h2>What to bring</h2>\n  <ul>\n    <li>Reusable bag</li>\n    <li>Cash and a card</li>\n    <li>Water</li>\n  </ul>\n</main>",
     "output": "Navigation shows two links; the second scrolls to #gallery.\nThe image has a text alternative describing the cloth stall.\nThe unordered list renders three bullet items.",
     "note": "The nav has an accessible name, the fragment link matches the main element's id, and the image alt describes what the picture communicates rather than repeating its filename."
    },
    {
     "title": "Ordered steps and description list",
     "code": "<h2>How to register</h2>\n<ol>\n  <li>Create an account.</li>\n  <li>Confirm your email address.</li>\n  <li>Choose a course.</li>\n</ol>\n<dl>\n  <dt>Workshop</dt>\n  <dd>A hands-on session with an instructor.</dd>\n  <dt>Course</dt>\n  <dd>A longer series of lessons with projects.</dd>\n</dl>",
     "output": "1. Create an account.\n2. Confirm your email address.\n3. Choose a course.\n\nWorkshop\n  A hands-on session with an instructor.\nCourse\n  A longer series of lessons with projects.",
     "note": "Order matters for the registration steps, so ol is right. The description list pairs each term with its definition."
    }
   ],
   "pitfalls": [
    "Writing alt text such as 'image of' or the filename. Screen readers already announce that it is an image; say what the image shows and why it matters.",
    "Using a div with click handlers instead of a link for navigation. Real links support keyboard focus, right-click copying, opening in a new tab and browser history for free.",
    "Nesting interactive content, such as putting an anchor inside a button or another anchor. That creates confusing focus and activation behaviour."
   ],
   "stretch": {
    "task": "Create a reading list with a page heading, a paragraph link to a local file called notes.html, three external links using https, and an image of a book with meaningful alt text, width and height. Include a two-step ordered list for how to borrow a book.",
    "hint": "Use target=\"_blank\" rel=\"noopener noreferrer\" on external links only if a new tab is truly helpful, and ensure emphasis is communicated in the link text or a note.",
    "solution": "<main>\n  <h1>Reading list</h1>\n  <p>Start with my <a href=\"notes.html\">reading notes</a>.</p>\n  <img src=\"/images/book.webp\" alt=\"Cover of The Design of Everyday Things\" width=\"300\" height=\"450\">\n  <h2>How to borrow</h2>\n  <ol>\n    <li>Find the book in the catalogue.</li>\n    <li>Collect it from the front desk.</li>\n  </ol>\n  <h2>Useful sites</h2>\n  <ul>\n    <li><a href=\"https://developer.mozilla.org/\" rel=\"noopener noreferrer\">MDN web docs</a></li>\n    <li><a href=\"https://www.w3.org/WAI/\" rel=\"noopener noreferrer\">W3C accessibility guidance</a></li>\n  </ul>\n</main>"
   },
   "interview": [
    {
     "q": "What is the difference between a relative and an absolute URL?",
     "a": "A relative URL is resolved against the current page's location, for example /images/photo.webp means the images folder at the site root, while photo.webp means a file in the same folder as the current document. An absolute URL includes the scheme and host, such as https://example.com/page. Relative URLs are convenient within one site; absolute URLs are needed when pointing to another origin or when the base address must be explicit."
    },
    {
     "q": "How should you write alt text for a decorative image?",
     "a": "Use an empty alt attribute, alt=\"\", so assistive technology skips it. Do not omit alt entirely: without it, some screen readers may announce the filename, and validators can flag the image. Decorative images include pure background flourishes and images whose information is already fully given in adjacent text."
    },
    {
     "q": "Why set width and height attributes on images?",
     "a": "Modern browsers can calculate the aspect ratio from width and height attributes and reserve space before the image downloads. That reduces cumulative layout shift, which improves reading comfort and Core Web Vitals. CSS can still make the image responsive with max-width:100% and height:auto."
    }
   ]
  },
  "Forms and semantic HTML": {
   "deepDive": [
    "A form collects input and sends it somewhere, usually with an HTTP method such as GET or POST. Every control should have an accessible name: connect a label to an input with matching for and id attributes, use fieldset and legend to group related choices, and choose the most specific input type such as email, number, date or checkbox. The button that submits a form should have type=\"submit\"; buttons that do something else should use type=\"button\" so they do not submit accidentally.",
    "Forms are also where security and privacy matter. Client-side validation improves the experience, but the server must validate and authorise every request again. Never trust hidden fields or query parameters to hold prices, roles or identity. Semantic markup such as header, nav, main, article, section, aside and footer gives the page landmarks that keyboard and screen-reader users can navigate. Landmarks and labels are not decoration: they are part of how the interface is operated."
   ],
   "steps": [
    "List every input, its purpose and the label a person will see; connect each label to a unique control id.",
    "Choose input types, autocomplete hints and constraints that match the data, such as type=\"email\", autocomplete=\"email\" and required where appropriate.",
    "Group related controls in fieldset elements with a legend, and give each button an explicit type.",
    "Test the form with keyboard only, a screen reader or accessibility inspector, and plan server-side validation for every field."
   ],
   "examples": [
    {
     "title": "An accessible contact form",
     "code": "<form action=\"/contact\" method=\"post\">\n  <fieldset>\n    <legend>Contact details</legend>\n    <label for=\"full-name\">Full name</label>\n    <input id=\"full-name\" name=\"full_name\" type=\"text\" autocomplete=\"name\" required>\n\n    <label for=\"email\">Email</label>\n    <input id=\"email\" name=\"email\" type=\"email\" autocomplete=\"email\" required>\n\n    <label for=\"topic\">Topic</label>\n    <select id=\"topic\" name=\"topic\">\n      <option value=\"course\">Course question</option>\n      <option value=\"billing\">Billing question</option>\n    </select>\n  </fieldset>\n  <label for=\"message\">Message</label>\n  <textarea id=\"message\" name=\"message\" rows=\"4\" required></textarea>\n  <button type=\"submit\">Send message</button>\n</form>",
     "output": "The browser exposes five named controls with labels.\nSubmitting sends POST data with the names full_name, email, topic and message.",
     "note": "The name attribute is what the server receives; the id is what the label points to. The fieldset legend groups related fields and the submit button is explicitly typed."
    },
    {
     "title": "Landmarks and an article",
     "code": "<body>\n  <header>\n    <a href=\"/\">Daily Notes</a>\n    <nav aria-label=\"Primary\"><a href=\"/archive\">Archive</a></nav>\n  </header>\n  <main>\n    <article>\n      <h1>Water in the city</h1>\n      <p>Published <time datetime=\"2026-02-14\">14 February 2026</time></p>\n      <p>The reservoir level rose after three days of rain.</p>\n    </article>\n  </main>\n  <footer><p>© 2026 Daily Notes</p></footer>\n</body>",
     "output": "Accessible landmarks: banner (header), navigation (nav), main and contentinfo (footer).\nOne article with an h1 and a machine-readable time value.",
     "note": "The time element gives both readable text and a datetime attribute. The nav label distinguishes it from other navigation regions on a larger site."
    }
   ],
   "walkthrough": {
    "image": "academy/code-academy-markup.webp",
    "title": "Accessible lesson controls and materials menu",
    "source": "static/index.html",
    "lines": "483–500",
    "alt": "Real Goks HTML from static/index.html lines 483 to 500 showing lesson headings, the materials menu and the completion button.",
    "caption": "Real markup from this repository showing labels, explicit button types and a details menu.",
    "credit": "",
    "points": [
     "The lesson heading is connected to the module label and metadata, so the control area reads in context.",
     "Each interactive button has type=\"button\" so it cannot accidentally submit a surrounding form.",
     "The materials menu uses native details and summary rather than a script-only dropdown, keeping keyboard behaviour built in.",
     "The mark-complete button is separate from the download controls and has clear text plus an accessible state that the script updates."
    ]
   },
   "pitfalls": [
    "Using placeholder text as the only label. Once someone types, the hint disappears and assistive technology may announce only 'edit text'.",
    "Omitting the button type inside a form. A button without type defaults to submit and can trigger an unintended request.",
    "Putting important information in an aria-label while leaving the visible label different. The accessible name should contain the visible text so voice-control users can refer to it."
   ],
   "stretch": {
    "task": "Create a booking form with a name, email, date, a checkbox agreeing to a cancellation policy, and a submit button. Group the details, label every control, choose appropriate input types and ensure the policy text is visible as well as associated with the checkbox.",
    "hint": "Put the date input inside the fieldset, use a label wrapping the checkbox and policy text, and include both name and id attributes.",
    "solution": "<form action=\"/bookings\" method=\"post\">\n  <fieldset>\n    <legend>Booking details</legend>\n    <label for=\"booking-name\">Name</label>\n    <input id=\"booking-name\" name=\"name\" type=\"text\" autocomplete=\"name\" required>\n    <label for=\"booking-email\">Email</label>\n    <input id=\"booking-email\" name=\"email\" type=\"email\" autocomplete=\"email\" required>\n    <label for=\"booking-date\">Preferred date</label>\n    <input id=\"booking-date\" name=\"date\" type=\"date\" required>\n  </fieldset>\n  <label>\n    <input type=\"checkbox\" name=\"policy\" value=\"accepted\" required>\n    I agree to the 48-hour cancellation policy.\n  </label>\n  <button type=\"submit\">Request booking</button>\n</form>"
   },
   "interview": [
    {
     "q": "Why is client-side validation not enough?",
     "a": "A user can disable JavaScript, edit the HTML, or send requests directly to the server. Client-side validation is for quick feedback and usability, but the server must validate types, ranges, formats and permissions independently. It must also enforce authentication, authorisation and business rules so manipulated requests cannot bypass them."
    },
    {
     "q": "What is a landmark in HTML?",
     "a": "A landmark is a semantic region that assistive technology can use for navigation, such as header (banner), nav, main, aside, section with an accessible name and footer (contentinfo). Landmarks let keyboard and screen-reader users jump between major parts of a page instead of reading everything from top to bottom."
    },
    {
     "q": "How do you group related form controls accessibly?",
     "a": "Use fieldset around the group and legend as its caption, for example a set of radio buttons for a delivery option. The legend names the group, and each control still needs its own label. This gives screen readers both the group context and the individual option name."
    }
   ]
  }
 },
 "css": {
  "What CSS does": {
   "deepDive": [
    "CSS (Cascading Style Sheets) controls how HTML is presented. A rule has a selector and declarations: the selector chooses elements, and each declaration sets a property such as color, font-size or display. The cascade decides which declaration wins when several rules match. It considers importance, specificity, source order and inheritance. Understanding the cascade lets you write small predictable rules instead of fighting styles with !important.",
    "Professional CSS is about systems, not individual screens. Design tokens store reusable values such as colours, spacing, type sizes and radii so light and dark themes stay consistent. Modern layout tools (Flexbox and Grid) handle alignment and responsiveness, while custom properties and media queries adapt to different conditions. Accessibility is part of styling too: text contrast, visible focus rings, readable line length and motion preferences all affect whether people can use the interface."
   ],
   "steps": [
    "Choose the lowest-specificity selector that expresses the target, such as a class or an attribute, instead of stacking ids and descendant selectors.",
    "Define reusable values as custom properties on :root and switch them for themes or dark mode.",
    "Style mobile-first, then add media queries only where the content actually needs more space.",
    "Check the computed styles in browser developer tools to see which rule won and why."
   ],
   "examples": [
    {
     "title": "A rule, a custom property and a hover state",
     "code": ":root {\n  --brand: #1f6f78;\n  --ink: #18242c;\n}\n\n.button {\n  padding: 10px 16px;\n  border: 1px solid var(--brand);\n  border-radius: 8px;\n  background: var(--brand);\n  color: white;\n  font: 600 0.9rem/1.2 system-ui, sans-serif;\n}\n\n.button:hover { filter: brightness(1.08); }\n.button:focus-visible { outline: 3px solid #f2b544; outline-offset: 2px; }",
     "output": "The button uses the teal custom property as its background.\nHover brightens it slightly; keyboard focus shows a visible 3px outline.",
     "note": "Using :focus-visible keeps a clear keyboard focus indicator without showing it for every mouse click. Custom properties let you change the brand colour in one place."
    },
    {
     "title": "Cascade and specificity",
     "code": "p { color: #555555; }\n.note { color: #1f6f78; }\n#intro { color: #8a2d2d; }\n\n<p class=\"note\" id=\"intro\">Important note</p>",
     "output": "Computed color: #8a2d2d\nWhy: the id selector has higher specificity than the class and element selectors.",
     "note": "Specificity is compared before source order. An id rule can make later overrides difficult; prefer classes and keep selectors flat and predictable."
    }
   ],
   "walkthrough": {
    "image": "academy/code-design-contrast.webp",
    "title": "WCAG contrast calculation in the Goks design library",
    "source": "design_lib.py",
    "lines": "41–50",
    "alt": "Real Goks Python from design_lib.py lines 41 to 50 showing relative luminance and contrast ratio calculations.",
    "caption": "Real code from this repository: colour choices are tested for contrast, not judged by eye alone.",
    "credit": "",
    "points": [
     "Relative luminance converts sRGB channels into linear light values before calculating contrast.",
     "The contrast ratio formula places the lighter luminance over the darker and adds 0.05 to both terms.",
     "Rounding to two decimals makes the result easy to compare with WCAG thresholds such as 4.5:1 for normal text and 3:1 for large text or UI boundaries.",
     "The design system uses the same calculation for both light and dark theme tokens so a colour change cannot silently break accessibility."
    ]
   },
   "pitfalls": [
    "Using !important to win arguments with the cascade. It hides specificity problems and makes later overrides harder; fix the selector structure instead.",
    "Setting fixed pixel heights on text containers. Text can wrap or zoom, causing clipping; use min-height or let content define height.",
    "Choosing colours only by eye. Verify text and background contrast ratios, including hover, disabled and dark-theme states."
   ],
   "stretch": {
    "task": "Create CSS for a card component using custom properties for colour, spacing and radius. Include a readable focus style for a link inside the card, a hover state that does not move layout, and a reduced-motion rule that disables any transition.",
    "hint": "Use :root variables, :focus-visible with outline and outline-offset, and @media (prefers-reduced-motion: reduce).",
    "solution": ":root {\n  --card-bg: #ffffff;\n  --card-ink: #1b252d;\n  --accent: #176b73;\n  --space: 16px;\n  --radius: 12px;\n}\n.card {\n  padding: var(--space);\n  border: 1px solid #d6dade;\n  border-radius: var(--radius);\n  background: var(--card-bg);\n  color: var(--card-ink);\n  transition: border-color 160ms ease;\n}\n.card:hover { border-color: var(--accent); }\n.card a:focus-visible { outline: 3px solid #f2b544; outline-offset: 3px; }\n@media (prefers-reduced-motion: reduce) {\n  .card { transition: none; }\n}"
   },
   "interview": [
    {
     "q": "How does the CSS cascade decide which rule applies?",
     "a": "Rules are sorted by origin and importance, then specificity, then order of appearance. Author styles with !important override normal author styles, and more specific selectors override less specific ones. If everything else is equal, the later rule wins. Inheritance also applies to inheritable properties such as color and font when no declaration matches the element itself."
    },
    {
     "q": "What is the difference between :focus and :focus-visible?",
     "a": ":focus matches whenever an element has focus, including after a mouse click. :focus-visible matches when the browser judges that a focus indicator is useful, especially for keyboard navigation. Styling :focus-visible lets you give keyboard users a strong visible indicator without always showing a ring after pointer clicks."
    },
    {
     "q": "Why use CSS custom properties?",
     "a": "Custom properties store values that can be reused and updated at runtime. They participate in the cascade, so a component can override a variable locally, and media queries or data attributes can switch a set of values for themes or responsive layouts. They reduce repetition and make design tokens practical in plain CSS."
    }
   ]
  },
  "The CSS box model": {
   "deepDive": [
    "Every visible element is laid out as a box with four layers: content, padding, border and margin. Content is the text or image itself, padding creates space inside the border, border wraps the padding, and margin creates space outside the border between elements. The default CSS box-sizing is content-box, where width and height refer only to the content, so padding and border are added on top. Setting box-sizing: border-box makes width include padding and border, which is usually much easier to reason about.",
    "Boxes also have a display type. Block boxes stack vertically and take available width unless constrained; inline boxes flow with text and ignore width, height and vertical margins; inline-block is like inline but accepts width, height and vertical margins. Margins between adjacent block elements can collapse, meaning the larger margin wins instead of adding. Understanding these rules explains why a layout is a few pixels off and why overflow occurs."
   ],
   "steps": [
    "Set *, *::before, *::after { box-sizing: border-box; } at the start of the stylesheet.",
    "Decide whether the component is block, inline or inline-block based on how it should flow with neighbours.",
    "Use padding for space inside a clickable or bordered area and margin for separation between independent blocks.",
    "Inspect the computed box in developer tools to see content, padding, border and margin sizes explicitly."
   ],
   "examples": [
    {
     "title": "Content-box versus border-box",
     "code": ".card {\n  box-sizing: content-box;\n  width: 300px;\n  padding: 20px;\n  border: 2px solid #333;\n}\n\n.panel {\n  box-sizing: border-box;\n  width: 300px;\n  padding: 20px;\n  border: 2px solid #333;\n}",
     "output": ".card total width = 300 + 20*2 + 2*2 = 344px\n.panel total width = 300px\nBoth have 20px padding and a 2px border.",
     "note": "With border-box, the 300px width includes the 40px horizontal padding and 4px borders, leaving 256px for content. This prevents components from overflowing their grid tracks."
    },
    {
     "title": "Centering with auto margins and spacing",
     "code": ".container {\n  width: min(100% - 32px, 720px);\n  margin-inline: auto;\n}\n\n.notice {\n  padding: 12px 16px;\n  margin-block: 16px;\n  border-left: 4px solid #1f6f78;\n  background: #eef7f8;\n}",
     "output": "The container is at most 720px wide, keeps 16px space on each side on small screens, and is centred horizontally.\nThe notice has inner spacing of 12px/16px and vertical separation of 16px, with a 4px accent border.",
     "note": "min(100% - 32px, 720px) provides responsive width without a media query. Logical properties margin-inline and margin-block map to left/right and top/bottom in horizontal writing modes."
    }
   ],
   "pitfalls": [
    "Adding padding after setting width:100% without border-box, causing the element to become wider than its parent and trigger horizontal scrolling.",
    "Expecting vertical margins to add together between stacked blocks. They can collapse to the larger margin, which is why consistent spacing systems help.",
    "Using margin to create space inside a button or card. Use padding for interior space and reserve margin for separation from surrounding elements."
   ],
   "stretch": {
    "task": "Create a responsive image card with border-box sizing, a 12px inner gap, a 1px border, rounded corners and a caption. Ensure the card takes full width up to 360px without overflowing and has 16px between neighbouring cards.",
    "hint": "Use width: min(100%, 360px), box-sizing: border-box, padding and margin-block, with img { display:block; width:100%; height:auto; }.",
    "solution": "* { box-sizing: border-box; }\n.card {\n  width: min(100%, 360px);\n  margin-block: 16px;\n  padding: 12px;\n  border: 1px solid #cfd6dc;\n  border-radius: 12px;\n}\n.card img { display: block; width: 100%; height: auto; }\n.card figcaption { margin-top: 8px; font: 0.85rem/1.4 system-ui, sans-serif; }"
   },
   "interview": [
    {
     "q": "What is margin collapsing?",
     "a": "In normal block flow, the top and bottom margins of adjacent block elements can combine into a single margin whose size is the larger of the two, rather than their sum. Margins can also collapse between a parent and its first or last child if there is no border, padding or clearance separating them. Flex and grid items do not collapse margins in the same way."
    },
    {
     "q": "Why is box-sizing: border-box recommended?",
     "a": "It makes an element's declared width and height include its padding and border, so adding inner spacing does not unexpectedly expand the box beyond a grid column or container. It is especially helpful for responsive layouts where widths are expressed as percentages or fr units. Most design systems set it globally with the universal selector."
    },
    {
     "q": "When would you use inline-block instead of flex?",
     "a": "Inline-block keeps an element in the text flow and lets it accept width, height and vertical padding, which is useful for small badges or inline controls. Flex is better when you need to arrange multiple children along an axis with alignment, wrapping and flexible sizing. Choose the simplest layout model that clearly expresses the relationship."
    }
   ]
  },
  "Flexbox, Grid and responsive design": {
   "deepDive": [
    "Flexbox is a one-dimensional layout system: it arranges items along a row or column and distributes free space with justify-content, align-items and flex-grow, flex-shrink and flex-basis. It is ideal for navigation bars, button rows, media objects and centring content. CSS Grid is two-dimensional: you define rows and columns and place items into tracks. It is ideal for page layouts, dashboard cards and galleries. In practice, Grid often handles the outer structure and Flexbox handles components inside a grid cell.",
    "Responsive design means the layout adapts to available space and user needs, not just one phone width. Use fluid widths such as min(100%, 70rem), flexible grids such as repeat(auto-fit, minmax(min(100%, 16rem), 1fr)), and media queries at content breakpoints. Mobile-first CSS starts with the single-column experience and adds complexity when there is room. Also respect zoom, text resizing and prefers-reduced-motion; a layout that only works at one fixed pixel size is not truly responsive."
   ],
   "steps": [
    "Start with semantic HTML and a single-column mobile layout that is readable without CSS grid or flex.",
    "Use Flexbox for a single row or column of controls and Grid for a two-dimensional collection of cards or page regions.",
    "Prefer minmax and auto-fit so tracks wrap naturally before adding a media query.",
    "Test at 320px, 768px and desktop widths, with long text and keyboard focus, and check that nothing overflows horizontally."
   ],
   "examples": [
    {
     "title": "A responsive navigation bar with Flexbox",
     "code": ".site-header {\n  display: flex;\n  align-items: center;\n  justify-content: space-between;\n  gap: 12px;\n  flex-wrap: wrap;\n}\n.site-nav {\n  display: flex;\n  gap: 16px;\n  flex-wrap: wrap;\n}\n.site-header .brand { font-weight: 700; }",
     "output": "Brand and navigation sit on one line when space allows.\nWhen the viewport narrows, flex-wrap moves the navigation to the next line instead of overflowing.",
     "note": "Flexbox handles alignment and wrapping on one axis. Using gap avoids margin hacks between items."
    },
    {
     "title": "A responsive card grid with Grid and minmax",
     "code": ".cards {\n  display: grid;\n  grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr));\n  gap: 16px;\n}\n@media (max-width: 600px) {\n  .cards { gap: 12px; }\n}",
     "output": "At 360px the grid has one column.\nAt 760px it fits two or three columns depending on width.\nAt 1280px it fits four columns with equal free space.",
     "note": "auto-fit collapses empty tracks while auto-fill keeps them. min(100%, 240px) prevents a track from exceeding the container on very narrow screens."
    }
   ],
   "walkthrough": {
    "image": "academy/code-academy-responsive-css.webp",
    "title": "Responsive Academy layout rules",
    "source": "static/learning-academy.css",
    "lines": "334–363",
    "alt": "Real Goks CSS from static/learning-academy.css lines 334 to 363 showing tablet and phone responsive rules.",
    "caption": "Real CSS from this repository showing a desktop layout that simplifies at tablet and phone breakpoints.",
    "credit": "",
    "points": [
     "At wider sizes the Academy uses a two-column layout with a lesson sidebar and main content.",
     "Around tablet width the layout drops to one main column and lets the curriculum become normal page content rather than a fixed sidebar.",
     "On phones the sidebar becomes a horizontal scrollable course strip and repeated grids collapse to one column.",
     "Each breakpoint removes complexity instead of adding new features, which keeps the mobile experience fast and readable."
    ]
   },
   "pitfalls": [
    "Building desktop-first and trying to patch a broken phone layout with fixed widths and overflow:hidden.",
    "Using grid-template-columns: repeat(3, 1fr) without a minimum width, causing cards and text to become too narrow on small screens.",
    "Thinking Flexbox and Grid are competitors. Use each for what it is best at, and remember that grid items can also be flex containers."
   ],
   "stretch": {
    "task": "Create a responsive dashboard with a header, a row of three summary cards and a two-column content area on desktop that becomes one column below 720px. Use Grid for the cards and content regions, and Flexbox for the header alignment.",
    "hint": "Use repeat(auto-fit, minmax(min(100%, 180px), 1fr)) for the summary cards and a media query for the content grid.",
    "solution": ".dashboard { max-width: 1120px; margin: auto; padding: 16px; }\n.topbar { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }\n.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 180px), 1fr)); gap: 12px; margin: 16px 0; }\n.content { display: grid; grid-template-columns: 2fr 1fr; gap: 16px; }\n@media (max-width: 720px) {\n  .content { grid-template-columns: 1fr; }\n}"
   },
   "interview": [
    {
     "q": "When would you choose CSS Grid over Flexbox?",
     "a": "Choose Grid when you need to control both rows and columns at once, such as a page layout, dashboard or equal-height card gallery. Choose Flexbox when items flow along one axis and you want them to share or wrap that space, such as a navigation bar or toolbar. Many interfaces use both: Grid for the page skeleton and Flexbox for components inside it."
    },
    {
     "q": "What does minmax(0, 1fr) do and why is it useful?",
     "a": "minmax(0, 1fr) defines a grid track that can shrink to zero and shares remaining space equally. Plain 1fr has an automatic minimum based on content, so a long unbreakable word or a wide code block can force the track wider than its share. minmax(0, 1fr) allows the track to stay within the container and lets inner elements scroll or wrap."
    },
    {
     "q": "How do you make a layout responsive without many media queries?",
     "a": "Use fluid sizing and intrinsic layout: min() and clamp() for widths and typography, max-width containers, flex-wrap, and auto-fit grids with minmax. These rules respond continuously to available space. Add media queries only when the content needs a structural change, such as moving a sidebar below the main content."
    }
   ]
  }
 },
 "javascript": {
  "What JavaScript does": {
   "deepDive": [
    "JavaScript is the programming language browsers use to make web pages interactive. HTML provides structure, CSS provides presentation and JavaScript responds to events, changes the DOM and requests data. Browsers run JavaScript in a single main thread using an event loop: synchronous code runs on the call stack, while timers, network requests and user events are queued and handled later. That is why a long loop can freeze a page and why asynchronous code often uses callbacks, Promises and async/await.",
    "JavaScript can also run outside the browser, for example in Node.js on a server or in tooling. The language has dynamic types and a few famous quirks: == performs type coercion, while === compares without coercion; several values are falsy; and accessing a missing property gives undefined. Modern code uses strict mode, const and let, modules, explicit DOM APIs and event listeners. When manipulating user content, prefer textContent or careful escaping rather than injecting raw HTML."
   ],
   "steps": [
    "Decide whether the task belongs in HTML, CSS or JavaScript; use the simplest layer that can do the job.",
    "Keep JavaScript in a separate file loaded with defer so the HTML parses before the script queries the DOM.",
    "Select elements once, attach event listeners, and update content with textContent unless HTML is genuinely required.",
    "Open the browser console to read errors and test small changes before adding more features."
   ],
   "examples": [
    {
     "title": "Connecting JavaScript to a page",
     "code": "<button id=\"greet\" type=\"button\">Say hello</button>\n<p id=\"message\" aria-live=\"polite\"></p>\n<script>\n  const button = document.querySelector(\"#greet\");\n  const message = document.querySelector(\"#message\");\n  button.addEventListener(\"click\", () => {\n    message.textContent = \"Hello from JavaScript!\";\n  });\n</script>",
     "output": "Initially the paragraph is empty.\nAfter clicking the button, the paragraph reads: Hello from JavaScript!",
     "note": "The script runs after the elements exist because it is at the end of the body. textContent treats the string as text, not HTML, so it is safe for user-provided content."
    },
    {
     "title": "Synchronous order and a timer",
     "code": "console.log(\"one\");\nsetTimeout(() => console.log(\"three\"), 0);\nconsole.log(\"two\");",
     "output": "one\ntwo\nthree",
     "note": "The timer callback is queued and runs after the current synchronous code finishes, even with a zero delay. This scheduling model explains why code after an async call often runs before its callback."
    }
   ],
   "pitfalls": [
    "Putting script tags in the head without defer or a DOMContentLoaded listener, then wondering why querySelector returns null before the element exists.",
    "Using == instead of ===. Loose equality converts types and can make different values appear equal; strict equality is easier to predict.",
    "Inserting untrusted strings with innerHTML. That can execute injected scripts or break markup; use textContent or a vetted sanitizer."
   ],
   "stretch": {
    "task": "Create a page with one paragraph and a button. Clicking the button should toggle the paragraph between two messages and update the button's aria-pressed attribute. Use addEventListener and textContent.",
    "hint": "Keep a boolean state variable. Set paragraph.textContent based on the state and call button.setAttribute(\"aria-pressed\", String(state)).",
    "solution": "const button = document.querySelector(\"#toggle\");\nconst output = document.querySelector(\"#output\");\nlet active = false;\nbutton.addEventListener(\"click\", () => {\n  active = !active;\n  output.textContent = active ? \"Details are visible.\" : \"Details are hidden.\";\n  button.setAttribute(\"aria-pressed\", String(active));\n});\n\n<!-- HTML: <button id=\"toggle\" type=\"button\" aria-pressed=\"false\">Toggle details</button><p id=\"output\">Details are hidden.</p> -->"
   },
   "interview": [
    {
     "q": "What is the JavaScript event loop?",
     "a": "The event loop coordinates the call stack and task queues. Synchronous code runs on the stack until it is empty. Then the loop takes ready callbacks from the queue and runs them, with microtasks such as Promise reactions processed before the next rendering opportunity. This allows a single thread to handle many events without blocking on timers or network I/O."
    },
    {
     "q": "Why prefer === over ==?",
     "a": "=== checks equality without automatic type conversion, so values of different types are not equal. == performs coercion rules that are easy to misremember, such as '' == 0 being true. Strict equality plus explicit conversion makes intent clearer and avoids subtle bugs."
    },
    {
     "q": "What is progressive enhancement?",
     "a": "It means building a useful baseline experience with semantic HTML and server or static content, then layering CSS and JavaScript enhancements when supported. If a script fails or is disabled, core content and navigation still work. It improves resilience, accessibility and performance."
    }
   ]
  },
  "Variables, values and functions": {
   "deepDive": [
    "JavaScript values fall into primitive types (string, number, boolean, null, undefined, symbol, bigint) and objects (including arrays and functions). Primitives are copied by value; objects are accessed through references, so two variables can point to the same object and a change through one is visible through the other. Use const by default for bindings that are not reassigned and let when reassignment is needed; avoid var in modern code because its function scope and hoisting cause confusing bugs.",
    "Functions are reusable blocks of code and also values. You can declare them, assign arrow functions to variables, pass them as callbacks and return them from other functions. Parameters receive arguments by position; default parameters apply when an argument is undefined; rest parameters collect remaining arguments into an array. A closure is a function that keeps access to the lexical scope where it was created, which is how callbacks can remember values. Always check input types and handle invalid data explicitly."
   ],
   "steps": [
    "Choose const for values that will not be rebound and let only when you truly need to reassign.",
    "Break logic into small functions with clear names and one job each; return results instead of relying on shared mutable state.",
    "Use template literals for readable strings and destructuring for pulling named values out of objects and arrays.",
    "Test functions with normal, boundary and invalid inputs in the browser console or a test runner."
   ],
   "examples": [
    {
     "title": "Values, constants and a pure function",
     "code": "const price = 120;\nlet quantity = 2;\n\nfunction totalCost(unitPrice, count) {\n  return unitPrice * count;\n}\n\nconst total = totalCost(price, quantity);\nconsole.log(`Total: ${total}`);\nquantity = 3;\nconsole.log(totalCost(price, quantity));",
     "output": "Total: 120\n360",
     "note": "price is never reassigned, so const fits. quantity changes, so it uses let. The function returns a number rather than printing, making it reusable elsewhere."
    },
    {
     "title": "Objects, arrays and mutation",
     "code": "const user = { name: \"Ada\", skills: [\"HTML\"] };\nconst sameUser = user;\nsameUser.skills.push(\"CSS\");\nconsole.log(user.skills);\nconst copy = { ...user, skills: [...user.skills] };\ncopy.skills.push(\"JavaScript\");\nconsole.log(user.skills, copy.skills);",
     "output": "[\"HTML\", \"CSS\"]\n[\"HTML\", \"CSS\"] [\"HTML\", \"CSS\", \"JavaScript\"]",
     "note": "const prevents reassigning the user binding, not changing the object. The spread copy creates a new object and a new skills array, so the final push only affects copy."
    }
   ],
   "pitfalls": [
    "Thinking const makes an object immutable. It only prevents reassigning the variable; object properties and arrays can still change unless you freeze them or use immutable updates.",
    "Relying on automatic type coercion. Convert inputs deliberately with Number(), String() or Boolean() and check Number.isFinite where appropriate.",
    "Losing this inside callbacks. Arrow functions inherit this from the surrounding scope; regular functions get this from how they are called. Choose deliberately and prefer explicit parameters over relying on this."
   ],
   "stretch": {
    "task": "Write a function formatPrice(amount, currency = \"USD\") that returns a string with two decimal places, for example '$12.50'. Return 'Invalid amount' when amount is not a finite number. Use it for two different values and explain why the default parameter helps.",
    "hint": "Use Number(amount), Number.isFinite and toFixed(2). Map USD to $ and otherwise include the currency code.",
    "solution": "function formatPrice(amount, currency = \"USD\") {\n  const value = Number(amount);\n  if (!Number.isFinite(value)) return \"Invalid amount\";\n  const symbol = currency === \"USD\" ? \"$\" : currency + \" \";\n  return symbol + value.toFixed(2);\n}\n\nconsole.log(formatPrice(12.5));        // $12.50\nconsole.log(formatPrice(\"8\", \"EUR\"));  // EUR 8.00\nconsole.log(formatPrice(\"abc\"));       // Invalid amount\n\n// The default keeps the common USD case short while still allowing another currency."
   },
   "interview": [
    {
     "q": "What is the difference between let, const and var?",
     "a": "let and const are block-scoped and do not create properties on the global object. const prevents reassignment of the binding but does not freeze objects. var is function-scoped, is hoisted and initialised as undefined, and is generally avoided in modern code because those rules make bugs harder to spot."
    },
    {
     "q": "What is a closure?",
     "a": "A closure is a function together with the lexical environment in which it was created. It lets the function keep reading or updating variables from an outer scope after that outer function has returned. Closures power callbacks, event handlers, module patterns and functions that return specialised functions."
    },
    {
     "q": "Why does const object mutation surprise people?",
     "a": "const guarantees only that the binding cannot be assigned a different value. An object or array stored in a const binding is still mutable through its properties or methods. To make an object shallowly immutable, use Object.freeze; for reliable immutable updates, create new objects and arrays with spread or dedicated libraries."
    }
   ]
  },
  "Events and the DOM": {
   "deepDive": [
    "The DOM represents the page as a tree of nodes. JavaScript can find elements with querySelector and querySelectorAll, read and change their text, attributes, classes and styles, and create or remove nodes. Changes to the DOM are reflected by the browser when it next recalculates styles and layout. For performance, batch reads and writes instead of alternating them in a loop, and avoid rebuilding large subtrees when a small text update will do.",
    "Events are notifications that something happened: a click, key press, form submit, input change or network completion. addEventListener registers a listener, and the event object carries details such as the target element, key or form data. Events bubble from the target up through ancestors, which enables event delegation: attach one listener to a list container and inspect event.target for the clicked item. Always support keyboard interaction, use semantic controls, and call preventDefault only when you truly intend to replace the browser's default action."
   ],
   "steps": [
    "Select a stable container and the elements you need, storing references instead of querying repeatedly.",
    "Attach listeners for the specific events the control needs, such as click for buttons, input for live text and submit for forms.",
    "Update the DOM with textContent and classList/toggleAttribute rather than inline styles and raw HTML strings.",
    "Test with mouse, keyboard and assistive technology, and remove listeners when a component is destroyed."
   ],
   "examples": [
    {
     "title": "Adding and completing tasks safely",
     "code": "<ul id=\"tasks\"></ul>\n<button id=\"add\" type=\"button\">Add sample</button>\n<script>\n  const list = document.querySelector(\"#tasks\");\n  document.querySelector(\"#add\").addEventListener(\"click\", () => {\n    const item = document.createElement(\"li\");\n    const text = document.createElement(\"span\");\n    text.textContent = \"Review lesson notes\";\n    const done = document.createElement(\"button\");\n    done.type = \"button\";\n    done.textContent = \"Complete\";\n    done.addEventListener(\"click\", () => {\n      item.toggleAttribute(\"data-done\");\n      done.textContent = item.hasAttribute(\"data-done\") ? \"Undo\" : \"Complete\";\n    });\n    item.append(text, done);\n    list.append(item);\n  });\n</script>",
     "output": "Clicking Add sample appends one list item with a Complete button.\nClicking Complete toggles data-done on the item and changes the label to Undo.",
     "note": "createElement and textContent avoid injecting HTML. The nested button has type=\"button\" and its own listener updates only the affected item."
    },
    {
     "title": "Event delegation on a list",
     "code": "<ul id=\"menu\">\n  <li><button type=\"button\" data-action=\"edit\">Edit</button></li>\n  <li><button type=\"button\" data-action=\"delete\">Delete</button></li>\n</ul>\n<script>\n  document.querySelector(\"#menu\").addEventListener(\"click\", (event) => {\n    const button = event.target.closest(\"button[data-action]\");\n    if (!button) return;\n    console.log(\"Action:\", button.dataset.action);\n  });\n</script>",
     "output": "Clicking Edit logs: Action: edit\nClicking Delete logs: Action: delete",
     "note": "One listener handles all current and future buttons. closest() finds the nearest matching ancestor, which matters when a button contains an icon element."
    }
   ],
   "walkthrough": {
    "image": "academy/code-learning-academy-ui.webp",
    "title": "Lesson completion state and navigation",
    "source": "static/learning-academy.js",
    "lines": "171–180",
    "alt": "Real Goks code from static/learning-academy.js lines 171 to 180 showing accessible completion state and previous/next lesson controls.",
    "caption": "Real Academy code from this repository updating button state and labels after a lesson changes.",
    "credit": "",
    "points": [
     "The mark-complete button keeps its visible text in sync with stored progress and sets aria-pressed for assistive technology.",
     "Previous and next buttons are disabled when there is no lesson in that direction instead of silently doing nothing.",
     "Dataset attributes on the buttons carry the destination lesson title, so the same handler can navigate without extra global state.",
     "The active lesson in the module list receives aria-current while other items have it removed, keeping state consistent."
    ]
   },
   "pitfalls": [
    "Adding click listeners to div elements that are not keyboard focusable. Use a real button or anchor so Enter, Space and focus behaviour work correctly.",
    "Querying the DOM before it is parsed. Load the script with defer or place it after the markup, or wait for DOMContentLoaded.",
    "Using innerHTML with user or API text. It can create cross-site scripting vulnerabilities; use textContent or build elements explicitly."
   ],
   "stretch": {
    "task": "Build a counter with a displayed value, an increment button and a reset button. Add a keyboard shortcut using the ArrowUp key on the document and make sure the displayed value updates with aria-live. Use one function to render the value.",
    "hint": "Keep the count in a variable, write render() to update the text, and attach listeners with addEventListener. For the keyboard shortcut, check event.key === \"ArrowUp\".",
    "solution": "let count = 0;\nconst output = document.querySelector(\"#count\");\nfunction render() {\n  output.textContent = String(count);\n}\ndocument.querySelector(\"#increment\").addEventListener(\"click\", () => { count += 1; render(); });\ndocument.querySelector(\"#reset\").addEventListener(\"click\", () => { count = 0; render(); });\ndocument.addEventListener(\"keydown\", (event) => {\n  if (event.key === \"ArrowUp\") { count += 1; render(); }\n});\nrender();\n\n<!-- HTML: <p id=\"count\" aria-live=\"polite\">0</p><button id=\"increment\" type=\"button\">Increment</button><button id=\"reset\" type=\"button\">Reset</button> -->"
   },
   "interview": [
    {
     "q": "What is event delegation?",
     "a": "Event delegation attaches a single listener to a parent element and uses event bubbling to handle events from its descendants. It reduces the number of listeners, works for elements added later and simplifies cleanup. Use event.target.closest(selector) to find the relevant control and check that it exists before acting."
    },
    {
     "q": "What is the difference between textContent and innerHTML?",
     "a": "textContent reads or writes the text content of a node and treats the string as plain text, so it does not parse tags or run scripts. innerHTML parses a string as HTML, which is useful for trusted templates but dangerous with user input because it can introduce cross-site scripting or break the DOM structure."
    },
    {
     "q": "Why is preventDefault used on form submit events?",
     "a": "Normally submitting a form navigates or reloads according to the form's action and method. Calling preventDefault stops that browser action so JavaScript can validate the fields and send the request with fetch or XMLHttpRequest. The handler should still provide clear validation messages and keep a server-side endpoint for when JavaScript is unavailable."
    }
   ]
  }
 },
 "math": {
  "Algebra and functions": {
   "deepDive": [
    "Algebra uses symbols to describe relationships that stay true when numbers change. A variable represents an unknown or changing quantity, an expression combines variables and constants with operations, and an equation states that two expressions are equal. Solving an equation means finding every value of the variable that makes the statement true, while keeping the equation balanced by doing the same operation to both sides. Rearranging formulas is the same skill: isolate the quantity you want to know.",
    "A function is a rule that assigns exactly one output to each allowed input. The notation f(x) names the output for input x; the set of allowed inputs is the domain and the set of possible outputs is the range. Functions can be linear (constant rate of change), quadratic (constant second difference), exponential (constant ratio) and so on. Two useful habits are reading a graph by its intercepts and slope, and checking an algebraic answer by substituting it back into the original equation."
   ],
   "steps": [
    "Define what each variable means and what units it uses before writing an equation.",
    "Simplify each side separately, then isolate the unknown by applying inverse operations in reverse order.",
    "Check the answer in the original equation and in the context of the problem, including whether a negative or fractional answer makes sense.",
    "For functions, test several inputs, identify intercepts and turning points, and state the domain and range."
   ],
   "examples": [
    {
     "title": "Solving a linear equation and checking it",
     "code": "3x + 5 = 20\n3x = 20 - 5\n3x = 15\nx = 15 / 3\nx = 5\n\nCheck: 3(5) + 5 = 15 + 5 = 20 ✓",
     "output": "x = 5\nCheck: left side = 20, right side = 20",
     "note": "Subtract 5 from both sides, then divide both sides by 3. Substitution is not optional in professional work: it catches sign and arithmetic mistakes."
    },
    {
     "title": "A quadratic function and its roots",
     "code": "f(x) = x^2 - 5x + 6\nSolve f(x) = 0:\n(x - 2)(x - 3) = 0\nx = 2 or x = 3\n\nVertex x-coordinate: x = -b / (2a) = 5 / 2 = 2.5\nf(2.5) = 6.25 - 12.5 + 6 = -0.25\nRange for real inputs: f(x) >= -0.25",
     "output": "Roots: x = 2 and x = 3\nVertex: (2.5, -0.25)\nCheck f(2) = 4 - 10 + 6 = 0; f(3) = 9 - 15 + 6 = 0",
     "note": "Factoring reveals the roots because a product is zero only when one factor is zero. The vertex formula finds the minimum; the coefficient of x^2 is positive, so the parabola opens upward."
    }
   ],
   "pitfalls": [
    "Dividing by a variable without considering zero. If you divide both sides by x, you may lose the solution x = 0.",
    "Adding or subtracting only one term on a side of an equation instead of the whole expression.",
    "Confusing f(x) with multiplication. f(x) means the function value at x; f(x) = 2x + 3 is not the product f times x."
   ],
   "stretch": {
    "task": "A phone plan costs $8 per month plus $0.15 per minute of calls. Write a function C(m) for the monthly cost when m minutes are used. Find the cost for 120 minutes and solve for how many minutes give a $23 monthly bill.",
    "hint": "C(m) = 8 + 0.15m. For the second part solve 8 + 0.15m = 23 and check that the answer is non-negative.",
    "solution": "C(m) = 8 + 0.15m\nC(120) = 8 + 0.15(120) = 8 + 18 = 26\nSet C(m) = 23:\n8 + 0.15m = 23\n0.15m = 15\nm = 15 / 0.15 = 100\n\nOutput: 120 minutes costs $26; a $23 bill corresponds to 100 minutes.\nCheck: 8 + 0.15(100) = 8 + 15 = 23 ✓"
   },
   "interview": [
    {
     "q": "What is the difference between an expression and an equation?",
     "a": "An expression is a combination of values, variables and operations that evaluates to a value, such as 3x + 5. An equation asserts that two expressions are equal, such as 3x + 5 = 20. Equations are solved for values that make the statement true; expressions are simplified, evaluated or transformed."
    },
    {
     "q": "What do domain and range mean for a function?",
     "a": "The domain is the set of inputs for which the function is defined. The range is the set of outputs it can produce. For example, f(x) = 1/x has a domain excluding 0, and its range excludes 0. In applied problems, domain and range can also be restricted by physical constraints such as time or quantity being non-negative."
    },
    {
     "q": "How do you tell whether a graph represents a function?",
     "a": "For a function, each input in the domain must have exactly one output. On a graph with x as input, the vertical line test says that no vertical line may cross the graph more than once. A circle fails this test because one x value can produce two y values; a parabola opening upward passes it."
    }
   ]
  },
  "Calculus: change and accumulation": {
   "deepDive": [
    "Calculus gives precise language for change and accumulation. The derivative of a function measures how quickly its output changes as its input changes. Geometrically it is the slope of the tangent line; physically it can be speed from position or marginal cost from total cost. For powers, the derivative of x^n is n*x^(n-1) for constant n, and derivatives add linearly. The second derivative describes how the rate of change itself changes, which helps identify acceleration and curvature.",
    "Integration is the reverse process and measures accumulated change. The definite integral of a rate over an interval gives the total amount accumulated: integrating velocity gives displacement, and integrating a flow rate gives total volume. The fundamental theorem of calculus connects the two ideas: the integral from a to b of f(x) dx equals F(b) - F(a), where F is an antiderivative of f. Always state units and interpretation, not just the algebra."
   ],
   "steps": [
    "Identify whether the question asks for a rate of change (derivative) or a total accumulated amount (integral).",
    "Write the function or rate with clear variables and units.",
    "Apply the relevant rules, simplify, and if evaluating a derivative, state the input point.",
    "Interpret the result in context and check reasonableness using a graph, a rough numerical estimate or units."
   ],
   "examples": [
    {
     "title": "Differentiating a polynomial and evaluating at a point",
     "code": "f(x) = x^3 - 4x^2 + 2x\nf'(x) = 3x^2 - 8x + 2\nf'(2) = 3(2)^2 - 8(2) + 2\n       = 12 - 16 + 2\n       = -2",
     "output": "f'(x) = 3x^2 - 8x + 2\nf'(2) = -2\nAt x = 2, f is decreasing at a rate of 2 output units per input unit.",
     "note": "Differentiate term by term using the power rule. At x = 2 the instantaneous slope is negative, so a small increase in x initially decreases f."
    },
    {
     "title": "Accumulation with a definite integral",
     "code": "A rate is r(t) = 2t litres per minute for 0 <= t <= 3.\nTotal = integral from 0 to 3 of 2t dt\n      = [t^2] from 0 to 3\n      = 3^2 - 0^2\n      = 9 litres",
     "output": "Total accumulated = 9 litres\nAverage rate = 9 / 3 = 3 litres per minute",
     "note": "The antiderivative of 2t is t^2. Evaluating it at the endpoints gives the total volume. Units come from multiplying the rate unit by time unit."
    }
   ],
   "pitfalls": [
    "Forgetting the constant of integration when finding an indefinite integral. Write + C because every constant has derivative zero.",
    "Confusing the derivative's sign with the function's value. f'(x) < 0 means the function is decreasing, not that f(x) is negative.",
    "Ignoring units or the interval of validity. A rate formula for 0 <= t <= 3 should not be integrated beyond that interval without checking the model."
   ],
   "stretch": {
    "task": "A tank drains at a rate of 6 - t litres per minute for 0 <= t <= 6. Find the total amount drained over the six minutes and explain why the integral of the rate is non-negative even though the rate decreases.",
    "hint": "Integrate 6 - t from 0 to 6. Its antiderivative is 6t - t^2/2. Check the rate is non-negative on the interval.",
    "solution": "Total = integral from 0 to 6 of (6 - t) dt\n      = [6t - t^2/2] from 0 to 6\n      = (36 - 18) - 0\n      = 18 litres\n\nFor 0 <= t <= 6, 6 - t >= 0, so the rate stays non-negative and the accumulated amount increases to 18 litres.\nThe rate falls from 6 to 0 litres/min, so the average rate is 3 litres/min over 6 minutes, matching 18 litres."
   },
   "interview": [
    {
     "q": "What does the derivative represent in a real application?",
     "a": "It represents the instantaneous rate of change of one quantity with respect to another. If s(t) is position, s'(t) is velocity and s''(t) is acceleration. If C(q) is total cost for q items, C'(q) is marginal cost, the approximate extra cost of producing one more item."
    },
    {
     "q": "What is the fundamental theorem of calculus?",
     "a": "It connects differentiation and integration. The first part says the derivative of an accumulated area function recovers the original integrand. The second part says the definite integral of a continuous function over [a, b] equals F(b) - F(a) for any antiderivative F. In practice, it lets us compute total accumulation from an antiderivative."
    },
    {
     "q": "Why add +C to an indefinite integral?",
     "a": "An antiderivative is only determined up to an additive constant because the derivative of any constant is zero. If F(x) is an antiderivative of f(x), then F(x) + C is also one for any constant C. For a definite integral, the constant cancels when subtracting endpoint values."
    }
   ]
  },
  "Linear algebra: vectors and matrices": {
   "deepDive": [
    "Linear algebra studies vectors, matrices and linear transformations. A vector is an ordered list of numbers: it can represent a point, a direction, a list of features or a probability distribution. Vector addition combines components, scalar multiplication scales all components, and the dot product multiplies matching components and adds the results. The dot product measures alignment; it also gives a way to compute length and angle. In data science, rows of a dataset are often vectors of features.",
    "A matrix is a rectangular array of numbers that represents a linear transformation of vectors. Matrix multiplication applies one transformation after another, so the inner dimensions must match. The identity matrix leaves vectors unchanged, and an invertible square matrix has a determinant different from zero, meaning no essential information is lost. Eigenvectors are directions that a transformation only scales. These ideas underpin regression, principal component analysis, image transformations and neural networks."
   ],
   "steps": [
    "Write dimensions explicitly (rows × columns) before multiplying matrices or combining vectors.",
    "Check compatibility: vector dot products need equal lengths; matrix product A(m×n)B(n×p) produces an m×p matrix.",
    "Compute step by step and sanity-check magnitudes and signs against the geometry or application.",
    "Interpret the result in the problem's terms, such as a predicted value, a distance or a transformed coordinate."
   ],
   "examples": [
    {
     "title": "Dot product, length and angle",
     "code": "u = [2, 3]\nv = [4, -1]\nu · v = 2*4 + 3*(-1) = 8 - 3 = 5\n||u|| = sqrt(2^2 + 3^2) = sqrt(13) ≈ 3.606\n||v|| = sqrt(4^2 + (-1)^2) = sqrt(17) ≈ 4.123\ncos(theta) = 5 / (sqrt(13)*sqrt(17)) ≈ 0.3363\ntheta ≈ 70.35 degrees",
     "output": "u · v = 5\n||u|| ≈ 3.606, ||v|| ≈ 4.123\ntheta ≈ 70.35°",
     "note": "A positive dot product means the vectors point broadly in the same direction; zero would mean they are perpendicular. The cosine formula follows from the dot product identity u·v = ||u|| ||v|| cos(theta)."
    },
    {
     "title": "Multiplying a matrix by a vector",
     "code": "A = [[2, 1],\n     [1, 3]]\nx = [1, 2]\n\nA x = [2*1 + 1*2, 1*1 + 3*2]\n    = [4, 7]\n\ndet(A) = 2*3 - 1*1 = 5\nA^{-1} = (1/5) [[3, -1], [-1, 2]]",
     "output": "A x = [4, 7]\ndet(A) = 5 (non-zero, so A is invertible)\nA^{-1} = [[0.6, -0.2], [-0.2, 0.4]]",
     "note": "Each output component is a row of A dotted with x. Because the determinant is non-zero, the transformation can be reversed uniquely using the inverse matrix."
    }
   ],
   "pitfalls": [
    "Multiplying matrices component by component instead of using rows dotted with columns.",
    "Forgetting that matrix multiplication is not commutative: AB is usually not equal to BA.",
    "Assuming every square matrix has an inverse. A determinant of zero means the matrix is singular and collapses some directions."
   ],
   "stretch": {
    "task": "For vectors a = [1, 2, 2] and b = [3, 0, 4], compute the dot product, both lengths, the cosine of the angle between them and whether they are perpendicular.",
    "hint": "Use a·b = a1*b1 + a2*b2 + a3*b3, length = sqrt(sum of squares), and cos(theta) = a·b / (||a|| ||b||).",
    "solution": "a · b = 1*3 + 2*0 + 2*4 = 3 + 0 + 8 = 11\n||a|| = sqrt(1 + 4 + 4) = sqrt(9) = 3\n||b|| = sqrt(9 + 0 + 16) = sqrt(25) = 5\ncos(theta) = 11 / (3 * 5) = 11/15 ≈ 0.7333\ntheta ≈ arccos(0.7333) ≈ 42.83°\n\nThe vectors are not perpendicular because their dot product is 11, not 0. They point in a broadly similar direction."
   },
   "interview": [
    {
     "q": "What does the dot product measure?",
     "a": "It measures how much two vectors align. Algebraically it is the sum of products of matching components. Geometrically it equals the product of their lengths times the cosine of the angle between them. A positive result means an acute angle, zero means perpendicular, and a negative result means an obtuse angle."
    },
    {
     "q": "What is the determinant and why does it matter?",
     "a": "For a square matrix, the determinant is a scalar describing how the linear transformation scales area or volume. A zero determinant means the transformation collapses space onto a lower dimension, so no unique inverse exists. In solving linear systems, a non-zero determinant means there is a unique solution."
    },
    {
     "q": "Why is matrix multiplication defined with rows times columns?",
     "a": "That definition makes the matrix product correspond to composing linear transformations. Applying B then A to a vector x gives A(Bx) = (AB)x. It also lets each output component combine a row of A with the relevant components of B, which is why inner dimensions must match."
    }
   ]
  },
  "Probability and statistics": {
   "deepDive": [
    "Probability models uncertainty with numbers between 0 and 1. An event's probability is the long-run proportion of times it occurs under a stated model. The complement rule says P(not A) = 1 - P(A), the addition rule handles mutually exclusive events, and the multiplication rule for independent events gives P(A and B) = P(A)P(B). Conditional probability P(A|B) asks how the probability of A changes when we know B happened; it is the basis of Bayes' theorem and many diagnostic tests.",
    "Statistics uses data to estimate unknown quantities and quantify uncertainty. A random variable maps outcomes to numbers, and its expected value is the probability-weighted average. Measures of centre (mean, median) describe a typical value, while measures of spread (variance, standard deviation, interquartile range) describe variability. Sampling distributions describe how an estimate such as a sample mean varies from sample to sample. Always distinguish a population parameter from a sample estimate, and remember that correlation does not prove causation."
   ],
   "steps": [
    "Define the experiment or population, the outcome of interest and the sample space.",
    "Assign probabilities using symmetry, data or a stated model, and check they sum to 1.",
    "Compute the required probability or statistic step by step, keeping exact fractions when useful.",
    "Interpret the result with its assumptions and uncertainty range rather than presenting one number as certainty."
   ],
   "examples": [
    {
     "title": "Two fair coin tosses",
     "code": "Sample space: {HH, HT, TH, TT}, each outcome has probability 1/4.\nP(two heads) = 1/4 = 0.25\nP(at least one head) = 1 - P(TT) = 1 - 1/4 = 3/4 = 0.75\nP(exactly one head) = 2/4 = 0.5",
     "output": "P(two heads) = 1/4\nP(at least one head) = 3/4\nP(exactly one head) = 1/2",
     "note": "The complement rule is often faster than adding outcomes. 'At least one head' includes HH, HT and TH, which is everything except TT."
    },
    {
     "title": "Mean, median and sample standard deviation",
     "code": "Data: 4, 8, 6, 10, 12\nMean = (4 + 8 + 6 + 10 + 12) / 5 = 40 / 5 = 8\nSorted: 4, 6, 8, 10, 12 -> median = 8\nDeviations from mean: -4, 0, -2, 2, 4\nSquared deviations: 16, 0, 4, 4, 16 -> sum = 40\nSample variance s^2 = 40 / (5 - 1) = 10\nSample standard deviation s = sqrt(10) ≈ 3.162",
     "output": "Mean = 8, median = 8\nSample variance = 10\nSample standard deviation ≈ 3.162",
     "note": "The sample variance divides by n - 1 to correct bias when estimating variability from a sample. The median is resistant to extreme values; the mean uses every observation."
    }
   ],
   "pitfalls": [
    "Adding probabilities of events that are not mutually exclusive without subtracting the overlap.",
    "Using the population standard deviation formula when working with a sample; dividing by n instead of n - 1 underestimates variability.",
    "Treating a low p-value or a correlation as proof of causation. Study design, confounding and effect size matter."
   ],
   "stretch": {
    "task": "A test for a rare condition has sensitivity 0.95 and specificity 0.90. If 2% of people in a screening group have the condition, calculate the probability that a person who tests positive actually has it using Bayes' theorem. Explain why the answer may feel surprising.",
    "hint": "Let D be disease and + be a positive test. P(D)=0.02, P(+|D)=0.95, P(+|not D)=0.10. Compute P(+)=P(+|D)P(D)+P(+|not D)P(not D), then P(D|+)=P(+|D)P(D)/P(+).",
    "solution": "P(D) = 0.02, P(not D) = 0.98\nP(+|D) = 0.95, P(+|not D) = 1 - 0.90 = 0.10\n\nP(+) = 0.95*0.02 + 0.10*0.98\n     = 0.019 + 0.098\n     = 0.117\n\nP(D|+) = (0.95*0.02) / 0.117\n       = 0.019 / 0.117\n       ≈ 0.1624, or about 16.2%\n\nEven with a fairly good test, the condition is rare, so many positive results come from the large group without the condition. The base rate matters."
   },
   "interview": [
    {
     "q": "What is the difference between mean and median?",
     "a": "The mean is the sum divided by the count and uses every value, so extreme outliers can pull it strongly. The median is the middle value after sorting and is resistant to outliers. For skewed data such as incomes or house prices, the median often gives a better picture of a typical observation."
    },
    {
     "q": "What is the law of large numbers?",
     "a": "It says that as the number of independent trials grows, the sample average approaches the expected value under the model. It explains why long-run frequencies are stable even though individual outcomes are random. It does not guarantee that short sequences look balanced, which is a common misconception."
    },
    {
     "q": "What does a 95% confidence interval mean?",
     "a": "It comes from a procedure that, if repeated on many independent samples and assumptions hold, produces intervals containing the true parameter about 95% of the time. Once a particular interval is computed, it either contains the fixed parameter or it does not; the 95% describes the method's long-run coverage, not the probability of this one interval."
    }
   ]
  },
  "Explore maths with Wolfram Language": {
   "deepDive": [
    "Wolfram Language (the language used by Mathematica and Wolfram Cloud) is an expression-based language built for symbolic mathematics, data and visualisation. Everything is an expression with a head and arguments, written with square brackets for function calls and braces for lists, such as Solve[equation, variable] or Table[n^2, {n, 1, 5}]. It can manipulate exact symbols and fractions first, then approximate with N when a decimal is wanted. This makes it useful for exploring algebra, calculus, statistics and modelling before committing to a numerical workflow.",
    "A reliable way to use Wolfram Language is to state the question symbolically, choose the right built-in function, inspect the exact result, then visualise or approximate it. Useful habits include assigning variables with = only when needed, clearing symbols, checking assumptions, and using Plot to see behaviour. Always verify that a symbolic result makes sense in the original context; a tool can solve the equation you typed rather than the question you intended."
   ],
   "steps": [
    "Translate the word problem into symbols and define every variable clearly.",
    "Use an exact symbolic function such as Solve, D, Integrate or Simplify, and supply all needed arguments.",
    "Evaluate the result exactly, then use N or Plot when a decimal approximation or graph helps interpretation.",
    "Substitute the result back into the original expression or check units and assumptions."
   ],
   "examples": [
    {
     "title": "Symbolic algebra and calculus",
     "code": "Solve[3 x + 5 == 20, x]\nD[x^3 - 4 x^2 + 2 x, x]\nIntegrate[2 x, {x, 0, 3}]",
     "output": "{{x -> 5}}\n2 - 8 x + 3 x^2\n9",
     "note": "Solve returns a list of replacement rules; D differentiates; Integrate with a range evaluates the definite integral. The output 9 matches the area/accumulation calculation by hand."
    },
    {
     "title": "Lists, tables and numerical approximation",
     "code": "Table[n^2, {n, 1, 5}]\nTotal[{2, 4, 6, 8}]\nN[Pi, 10]\nPlot[x^2 - 5 x + 6, {x, 0, 5}]",
     "output": "{1, 4, 9, 16, 25}\n20\n3.141592654\nA parabola opening upward with roots near x = 2 and x = 3.",
     "note": "Table builds a list from an iterator, Total sums values, N gives a numerical approximation and Plot visualises the expression over an interval."
    }
   ],
   "pitfalls": [
    "Using parentheses instead of square brackets for function calls. Wolfram Language uses f[x] for functions and (x) only for grouping.",
    "Typing = when you meant == inside an equation. Single = assigns a value; == expresses equality in Solve.",
    "Rounding too early. Keep exact expressions and use N at the end so intermediate precision is not lost."
   ],
   "stretch": {
    "task": "Use Wolfram Language to solve x^2 - 7x + 10 == 0, find the derivative of f(x) = 3x^4 - 2x + 1, and create a table of f(n) for n from 1 to 4. Explain what the roots mean on a graph.",
    "hint": "Use Solve[..., x], D[3 x^4 - 2 x + 1, x] and Table[3 n^4 - 2 n + 1, {n, 1, 4}].",
    "solution": "Solve[x^2 - 7 x + 10 == 0, x]\n(* {{x -> 2}, {x -> 5}} *)\n\nD[3 x^4 - 2 x + 1, x]\n(* -2 + 12 x^3 *)\n\nTable[3 n^4 - 2 n + 1, {n, 1, 4}]\n(* {2, 45, 238, 761} *)\n\nThe roots x = 2 and x = 5 are where the parabola y = x^2 - 7x + 10 crosses the x-axis. Between them the quadratic is negative because it opens upward; outside them it is positive."
   },
   "interview": [
    {
     "q": "What is the difference between exact and numerical computation in Wolfram Language?",
     "a": "Exact computation keeps integers, fractions, roots and symbols as expressions, so results such as 1/3 or Pi remain exact and can be simplified symbolically. Numerical computation approximates values with a chosen precision, which is useful for plotting or comparison but can introduce rounding error. A good workflow stays exact as long as useful and applies N near the end."
    },
    {
     "q": "What does a replacement rule such as {x -> 5} mean?",
     "a": "A replacement rule associates a symbol with an expression. It does not assign x globally; it is a rule that can be applied using the replacement operator /. For example, x^2 /. {x -> 5} evaluates to 25. Solve returns rules so multiple solutions can be listed without overwriting x."
    },
    {
     "q": "How would you check a symbolic answer before using it?",
     "a": "Substitute the result back into the original equation or expression using replacement rules, simplify to see whether the required identity holds, and check the problem's domain and assumptions. For calculus, compare a derivative against a numerical difference quotient or inspect a plot; for integrals, differentiate the antiderivative. Tools need interpretation, not blind trust."
    }
   ]
  }
 },
 "data-science": {
  "What data science is": {
   "deepDive": [
    "Data science uses data, maths and programming to answer questions and support decisions. A data scientist does more than run AI tools: they check data quality, choose suitable methods, test ideas and explain results clearly to people who must act on them. The work usually follows a loop: understand the question, gather and inspect the data, prepare it, explore patterns, model or test relationships, communicate findings, and then monitor whether the conclusions still hold as new data arrives.",
    "The discipline sits at the intersection of programming, statistics and domain knowledge. Programming gives you tools to handle data too large for spreadsheets and to repeat your work exactly. Statistics gives you methods to separate real patterns from random noise. Domain knowledge tells you which questions matter, which relationships are plausible and what a result would mean in practice. Good data scientists document assumptions and limitations as carefully as results, because a misleading answer can be worse than no answer."
   ],
   "figure": {
    "image": "design/market-lagos.webp",
    "alt": "A busy Lagos market street with rows of stalls and shoppers",
    "caption": "Real-world questions often begin in places like this: a busy market where every interaction is a data point waiting to be observed, counted and understood.",
    "credit": "Photo: Zouzou Wizman, CC BY 2.0, via Wikimedia Commons"
   },
   "steps": [
    "Write the question and the decision it supports in one sentence before touching any data.",
    "Inspect the raw data: shape, column types, missing values, duplicates and obvious outliers.",
    "Choose an analysis method that fits the question and the data, not one that is fashionable.",
    "Communicate findings with clear charts, stated assumptions and explicit limitations."
   ],
   "examples": [
    {
     "title": "A first look at a dataset",
     "code": "import pandas as pd\nsales = pd.read_csv(\"sales.csv\")\nprint(sales.shape)\nprint(sales.dtypes)\nprint(sales.isna().sum())\nprint(sales.describe())",
     "output": "(4820, 6)\norder_id          object\nregion            object\namount           float64\nquantity           int64\nsale_date  datetime64[ns]\ncustomer          object\ndtype: object\norder_id       0\nregion        12\namount         38\nquantity        0\nsale_date       0\ncustomer        5\ndtype: int64\n               amount     quantity\ncount   4782.000000   4820.000000\nmean     142.638018      2.418672\nstd      118.920364      1.302458\nmin        1.500000      1.000000\n25%       64.000000      1.000000\n50%      110.250000      2.000000\n75%      180.000000      3.000000\nmax     2400.000000     12.000000",
     "note": "The first look reveals 12 missing regions and 38 missing amounts. The summary statistics show a wide range and a high maximum, which may be outliers or genuine large orders. These checks shape every later decision."
    },
    {
     "title": "A question, a metric and a result",
     "code": "import pandas as pd\nsales = pd.read_csv(\"sales.csv\")\nrevenue_by_region = sales.groupby(\"region\")[\"amount\"].sum().sort_values(ascending=False)\nprint(revenue_by_region.head())",
     "output": "region\nNorth      412880.50\nSouth      318440.20\nEast       204110.75\nWest       152330.10\nCentral     98210.45\nName: amount, dtype: float64",
     "note": "The question 'which region drives revenue?' is answered with a clear metric: total amount by region. Always state the metric and the time period, because 'best region' can change with the metric chosen."
    }
   ],
   "pitfalls": [
    "Starting with a model before understanding the data. A model on broken data produces confident nonsense.",
    "Reporting a result without stating the metric, time period and data quality caveats.",
    "Treating correlation as causation. Two variables can move together because of a third factor or pure chance."
   ],
   "stretch": {
    "task": "Take any CSV file you have. Write a short analysis plan with: one question the data can answer, the metric you will use, three data-quality checks you will run, and one way you will show the result.",
    "hint": "Use shape, dtypes, isna().sum() and describe() for the checks. A bar chart of grouped totals is a simple result display.",
    "solution": "Example plan for a delivery dataset:\nQuestion: Which delivery partner has the slowest median delivery time?\nMetric: median days from order to delivery, grouped by partner.\nChecks: row count and date range, missing delivery dates, duplicate order IDs.\nDisplay: sorted bar chart of median days with the sample size shown for each partner.\n\nThe plan forces you to define the metric and checks before analysis, which prevents cherry-picking results later."
   },
   "interview": [
    {
     "q": "What does a data scientist actually do?",
     "a": "A data scientist turns raw data into reliable answers and decisions. That includes clarifying the business question, collecting and cleaning data, exploring patterns, building and testing models or statistical analyses, and communicating results with their limitations. The specific tasks vary, but the through-line is turning uncertainty into evidence-based action."
    },
    {
     "q": "Why is data cleaning important before analysis?",
     "a": "Missing values, duplicates, wrong types and impossible values distort every later calculation. A single duplicated record can double a revenue total; a wrongly typed date can break a time series. Cleaning makes results trustworthy and repeatable, and documenting the cleaning steps lets others reproduce or challenge the work."
    },
    {
     "q": "How do you know if an analysis is good?",
     "a": "A good analysis answers the question it was asked, uses a clearly stated metric, checks data quality, accounts for uncertainty, and can be reproduced by someone else from the same data and code. It also states its limitations honestly. If a colleague cannot follow the reasoning from question to conclusion, the analysis is not yet complete."
    }
   ]
  },
  "NumPy arrays and pandas tables": {
   "deepDive": [
    "NumPy provides the n-dimensional array, the numerical foundation of scientific Python. Unlike a Python list, a NumPy array stores one data type in a contiguous block of memory, which makes vectorised operations fast and memory-efficient. You can apply arithmetic to whole arrays at once, slice rows and columns, filter with boolean masks and compute statistics without Python-level loops. Broadcasting rules extend smaller arrays to match larger ones during arithmetic.",
    "pandas builds on NumPy with two core structures: the Series (one labelled column) and the DataFrame (a table of Series sharing an index). A DataFrame lets you select columns by name, filter rows, add computed columns, sort, group and summarise. The index is both a label and a lookup structure, and understanding it prevents subtle bugs when aligning data. Most data-science workflows start with read_csv, inspect shape and dtypes, then use vectorised operations rather than row-by-row loops."
   ],
   "steps": [
    "Load the data and check shape, column names and dtypes before doing anything else.",
    "Select only the columns you need and convert dates and numbers to the correct types.",
    "Use vectorised operations (arithmetic, boolean masks, groupby) instead of Python loops over rows.",
    "Verify intermediate results with small samples and known totals before scaling to the full dataset."
   ],
   "examples": [
    {
     "title": "NumPy array operations",
     "code": "import numpy as np\nprices = np.array([120.0, 85.5, 240.0, 60.0, 175.0])\nprint(prices.mean())\nprint(prices[prices > 100])\nprint(prices * 1.15)\nprint(np.sort(prices))",
     "output": "136.1\n[120.  240.  175. ]\n[138.   98.325 276.    69.   201.25]\n[ 60.   85.5 120.  175.  240. ]",
     "note": "The boolean mask prices > 100 selects three values. Multiplying the whole array by 1.15 applies the increase to every element at once, which is the vectorised style NumPy is built for."
    },
    {
     "title": "pandas filtering and computed columns",
     "code": "import pandas as pd\norders = pd.DataFrame({\n    \"region\": [\"North\", \"South\", \"North\", \"East\"],\n    \"amount\": [120.0, 85.0, 240.0, 60.0],\n    \"quantity\": [2, 1, 3, 1],\n})\norders[\"unit_price\"] = orders[\"amount\"] / orders[\"quantity\"]\nnorth = orders[orders[\"region\"] == \"North\"]\nprint(orders)\nprint(north)",
     "output": "  region  amount  quantity  unit_price\n0  North   120.0         2        60.0\n1  South    85.0         1        85.0\n2  North   240.0         3        80.0\n3   East    60.0         1        60.0\n  region  amount  quantity  unit_price\n0  North   120.0         2        60.0\n2  North   240.0         3        80.0",
     "note": "The computed column divides amount by quantity to get unit price. The boolean mask selects only North rows. This two-step pattern (compute, then filter) covers most day-to-day pandas work."
    }
   ],
   "pitfalls": [
    "Looping over DataFrame rows with iterrows when a vectorised operation would be faster and less error-prone.",
    "Chaining assignments like df[df['a']>0]['b'] = 5, which can silently fail on a copy. Use .loc for explicit assignment.",
    "Assuming two DataFrames align row-by-row just because they have the same length. Alignment is by index label, not position."
   ],
   "stretch": {
    "task": "Create a DataFrame of five orders with columns region, amount and quantity. Add a column unit_price, filter to orders where amount > 100, and print the total amount for each region. Check your totals by hand for one region.",
    "hint": "Use orders['unit_price'] = orders['amount'] / orders['quantity'], a boolean mask for filtering, and groupby('region')['amount'].sum().",
    "solution": "import pandas as pd\norders = pd.DataFrame({\n    \"region\": [\"North\", \"South\", \"North\", \"East\", \"South\"],\n    \"amount\": [120.0, 85.0, 240.0, 60.0, 175.0],\n    \"quantity\": [2, 1, 3, 1, 2],\n})\norders[\"unit_price\"] = orders[\"amount\"] / orders[\"quantity\"]\nbig = orders[orders[\"amount\"] > 100]\nprint(big)\ntotals = orders.groupby(\"region\")[\"amount\"].sum()\nprint(totals)\n\n# North: 120 + 240 = 360, South: 85 + 175 = 260, East: 60\n# groupby output matches: North 360.0, South 260.0, East 60.0"
   },
   "interview": [
    {
     "q": "What is the difference between a NumPy array and a Python list?",
     "a": "A NumPy array stores elements of a single dtype in contiguous memory and supports vectorised arithmetic, broadcasting and fast slicing. A Python list stores references to arbitrary objects and requires Python-level iteration for element-wise operations. NumPy is much faster for numerical work on large data; lists are more flexible for mixed or heterogeneous content."
    },
    {
     "q": "What is broadcasting in NumPy?",
     "a": "Broadcasting is the rule that lets NumPy perform arithmetic on arrays of different shapes by treating smaller arrays as if they were stretched to match the larger one. A scalar broadcasts to any shape, and a (1, n) row array broadcasts against (m, n). This is why you can add a column mean to every row without writing an explicit loop."
    },
    {
     "q": "Why check dtypes after loading a CSV?",
     "a": "pandas infers types from the data, and inference can be wrong: a column with mixed numbers and text becomes object, a date stays a string, and a numeric ID becomes a float. Wrong dtypes break arithmetic, sorting and joins. Checking dtypes early and converting with astype or pd.to_datetime prevents silent errors later."
    }
   ]
  },
  "SQL and data queries": {
   "deepDive": [
    "SQL (Structured Query Language) is the standard language for asking questions about data stored in relational databases. A database organises data into tables of rows and columns, and a query selects, filters, joins and summarises that data. The core clauses form a logical order: FROM identifies the tables, WHERE filters rows, GROUP BY groups results, HAVING filters groups, SELECT chooses output columns and ORDER BY sorts them. SQL runs on the database server, so it can process data much larger than what fits in memory.",
    "Relational databases enforce structure: each table has typed columns, primary keys identify rows uniquely, and foreign keys link tables together. Joins combine related rows based on those keys. INNER JOIN keeps only matching rows; LEFT JOIN keeps every row from the left table and adds matches where they exist. Understanding join cardinality prevents the classic bug where a one-to-many join silently multiplies rows and inflates totals. SQL is also the backbone of analytics engineering, reporting pipelines and application backends."
   ],
   "steps": [
    "State the business question and identify which tables and columns contain the answer.",
    "Write the query in logical order (FROM, WHERE, GROUP BY, HAVING, SELECT, ORDER BY) and test it on a small subset first.",
    "Check row counts and totals before and after joins to catch unexpected multiplication.",
    "Explain the result in plain language, including any filters or exclusions that affect interpretation."
   ],
   "examples": [
    {
     "title": "Filter, group and sort",
     "code": "SELECT region, COUNT(*) AS order_count, ROUND(AVG(amount), 2) AS avg_amount\nFROM orders\nWHERE amount > 0 AND order_date >= '2026-01-01'\nGROUP BY region\nHAVING COUNT(*) >= 10\nORDER BY avg_amount DESC;",
     "output": "region  | order_count | avg_amount\n--------|-------------|----------\nNorth   |         412 |   148.30\nSouth   |         388 |   132.75\nEast    |         250 |   121.40\n\n(3 rows)",
     "note": "WHERE filters individual rows before grouping; HAVING filters groups after aggregation. The HAVING clause excludes regions with fewer than 10 orders, which avoids averages based on tiny samples."
    },
    {
     "title": "A LEFT JOIN that preserves all customers",
     "code": "SELECT c.customer_name, COUNT(o.order_id) AS order_count\nFROM customers c\nLEFT JOIN orders o ON o.customer_id = c.customer_id\nGROUP BY c.customer_name\nORDER BY order_count DESC\nLIMIT 5;",
     "output": "customer_name | order_count\n--------------|------------\nAda Nwosu     |          14\nChen Wei      |          11\nBisi Adeyemi  |           9\nKofi Mensah   |           7\nAmara Eze     |           6\n\n(5 rows)",
     "note": "LEFT JOIN keeps customers with zero orders (they appear with order_count 0). An INNER JOIN would silently drop them, which would change the answer to 'who are our most active customers'."
    }
   ],
   "walkthrough": {
    "image": "academy/code-sql-authorizer.webp",
    "title": "Read-only SQL authoriser in the Academy",
    "source": "academy_sql.py",
    "lines": "56–78",
    "alt": "Real Goks code from academy_sql.py lines 56 to 78 showing SELECT validation and the SQLite authorizer.",
    "caption": "Real code from this repository: the Academy SQL practice database is protected by a validation layer and an SQLite authorizer callback.",
    "credit": "",
    "points": [
     "The code first checks that the query is a SELECT statement, rejecting anything that could modify data.",
     "It then installs a SQLite authorizer callback that refuses operations outside a safe allowlist.",
     "This two-layer design means even a crafted query cannot write, delete or read files through the database connection.",
     "The lesson: database access should be restricted by enforcement at the engine level, not only by application checks."
    ]
   },
   "pitfalls": [
    "Using SELECT * in production queries. It pulls unnecessary columns, breaks when schema changes, and hides which fields you actually need.",
    "Forgetting that NULL is not zero. AVG ignores NULLs, COUNT(*) counts them, and comparisons with NULL are unknown, not false.",
    "Joining without checking key uniqueness. A many-to-many join multiplies rows and inflates every aggregate silently."
   ],
   "stretch": {
    "task": "Write a query that returns each product's name, total quantity sold and total revenue, sorted by revenue descending. Use the sales and products tables from the Academy sample database, and run it in the Academy SQL practice.",
    "hint": "Join sales to products on product_id, GROUP BY product_name, and compute SUM(quantity) and SUM(quantity * unit_price).",
    "solution": "SELECT p.product_name,\n       SUM(s.quantity) AS total_quantity,\n       SUM(s.quantity * p.unit_price) AS total_revenue\nFROM sales s\nINNER JOIN products p ON p.product_id = s.product_id\nGROUP BY p.product_name\nORDER BY total_revenue DESC;\n\n-- Check: pick one product and verify the total by hand from a few sample rows.\n-- If the row count after the join is much larger than the sales table,\n-- a key is not unique and the totals are inflated."
   },
   "interview": [
    {
     "q": "What is the difference between WHERE and HAVING?",
     "a": "WHERE filters individual rows before any grouping happens, and it cannot use aggregate functions. HAVING filters groups after GROUP BY has calculated aggregates, so it can reference things like COUNT(*) or SUM(amount). A useful rule: if the condition mentions an aggregate, it belongs in HAVING."
    },
    {
     "q": "When would you use LEFT JOIN instead of INNER JOIN?",
     "a": "Use LEFT JOIN when you need every row from the left table regardless of whether a match exists on the right, such as listing all customers including those with no orders. INNER JOIN drops unmatched rows. The choice changes the answer, so state which join you used and why when reporting results."
    },
    {
     "q": "What is a primary key and why does it matter for joins?",
     "a": "A primary key uniquely identifies each row in a table and cannot be NULL. When a foreign key references a primary key, the database guarantees each child row matches at most one parent row. That uniqueness is what makes joins predictable: a join on a unique key cannot multiply rows unexpectedly."
    }
   ]
  },
  "Charts and explaining results": {
   "deepDive": [
    "A chart is an argument about data. The best chart makes one point clearly: a trend over time, a comparison between categories, a distribution of values or a relationship between two variables. Choosing the chart type follows the question, not fashion. Line charts suit continuous time trends; bar charts suit comparisons across categories; histograms suit distributions; scatter plots suit relationships. A chart with two messages usually has neither, so resist adding every available series to one plot.",
    "Explaining results means connecting the chart to the decision. State what the axes are, what the data covers, what stands out, and what you would do next. Avoid charts that distort: truncated y-axes exaggerate differences, pie charts with many slices are hard to compare, and dual axes can suggest correlations that do not exist. Annotate the chart with the insight ('North grew 22% after the launch') rather than making the audience decode it. If the chart cannot stand alone with a caption, it is not finished."
   ],
   "steps": [
    "Decide the single message the chart must communicate and write it as one sentence.",
    "Choose the chart type that matches the question: trend, comparison, distribution or relationship.",
    "Clean the axes: start bars at zero, label units, avoid truncation unless clearly annotated.",
    "Add a title and caption that state the insight, not just the variables, and note the data source and period."
   ],
   "examples": [
    {
     "title": "A trend line for monthly revenue",
     "code": "import matplotlib.pyplot as plt\nimport pandas as pd\nsales = pd.read_csv(\"sales.csv\", parse_dates=[\"sale_date\"])\nmonthly = sales.groupby(sales[\"sale_date\"].dt.to_period(\"M\"))[\"amount\"].sum()\nfig, ax = plt.subplots()\nax.plot(monthly.index.astype(str), monthly.values, marker=\"o\")\nax.set_title(\"Monthly revenue, 2025–2026\")\nax.set_xlabel(\"Month\")\nax.set_ylabel(\"Revenue (USD)\")\nfig.tight_layout()\nfig.savefig(\"revenue_trend.png\", dpi=150)",
     "output": "A line chart with 12 monthly points rising from about 210k in January to 340k in December.\nThe y-axis starts at 0 and is labelled in USD.",
     "note": "The chart answers 'is revenue growing?' at a glance. The title states the period, the axes have units, and the marker makes individual months readable."
    },
    {
     "title": "A comparison bar chart with the insight in the caption",
     "code": "import matplotlib.pyplot as plt\nrevenue = {\"North\": 412.9, \"South\": 318.4, \"East\": 204.1, \"West\": 152.3}\nfig, ax = plt.subplots()\nax.bar(revenue.keys(), revenue.values(), color=\"#1f6f78\")\nax.set_title(\"Revenue by region (thousands USD)\")\nax.set_ylabel(\"Revenue (USD thousands)\")\nfor i, v in enumerate(revenue.values()):\n    ax.text(i, v + 8, f\"{v:.0f}\", ha=\"center\", fontsize=9)\nfig.tight_layout()",
     "output": "Four bars sorted by value. North is tallest at 413k, West shortest at 152k.\nValue labels sit above each bar.",
     "note": "The caption would read: 'North leads with 413k, about 2.7× West. Investigate whether the gap is population, pricing or channel mix before acting.' The chart shows the pattern; the caption directs the decision."
    }
   ],
   "pitfalls": [
    "Truncating the y-axis on a bar chart, which exaggerates differences. Bars must start at zero because length encodes magnitude.",
    "Using a pie chart for more than three or four categories. Humans compare angles poorly; a sorted bar chart is almost always clearer.",
    "Publishing a chart with no title, axis labels or time period. An unlabelled chart invites every reader to invent a different story."
   ],
   "stretch": {
    "task": "Create a chart that answers: 'Did delivery times improve after the new courier?' Use the delivery dataset, choose an appropriate chart type, and write a two-sentence caption that states the pattern and the next step.",
    "hint": "If delivery time is continuous over dates, a line chart of weekly medians works. Compare the period before and after the courier change.",
    "solution": "import matplotlib.pyplot as plt\nimport pandas as pd\ndeliveries = pd.read_csv(\"deliveries.csv\", parse_dates=[\"delivery_date\"])\nweekly = deliveries.groupby(deliveries[\"delivery_date\"].dt.to_period(\"W\"))[\"days\"].median()\nfig, ax = plt.subplots()\nax.plot(weekly.index.astype(str), weekly.values, marker=\"o\")\nax.axvline(x=\"2026-03-01\", color=\"red\", linestyle=\"--\", label=\"New courier\")\nax.set_title(\"Median delivery days by week\")\nax.set_ylabel(\"Days\")\nax.legend()\nfig.tight_layout()\n\n# Caption: 'Median delivery time fell from 4.8 to 3.1 days after the courier\n# change in March. The improvement held for eight weeks, so the next step is\n# to confirm with a controlled comparison before rolling out to all regions.'"
   },
   "interview": [
    {
     "q": "How do you choose a chart type?",
     "a": "Match the chart to the question. Trend over time: line chart. Compare categories: bar chart. Distribution: histogram or box plot. Relationship: scatter plot. Composition over time: stacked area, used sparingly. The chart type should make the intended comparison easy without explanation, and the simplest type that works is usually best."
    },
    {
     "q": "What makes a chart misleading?",
     "a": "Truncated axes on bar charts, dual y-axes that imply false correlations, pie charts with too many slices, cherry-picked time ranges, and missing units or periods. A misleading chart is not always intentional; unclear labels and default settings can distort as easily as manipulation. Always check what the axes encode and whether the visual proportion matches the data proportion."
    },
    {
     "q": "How do you communicate a result to a non-technical audience?",
     "a": "Lead with the decision-relevant sentence ('Revenue grew 22% after the launch'), support it with one clear chart, state the data period and any caveats, and finish with a recommended next step. Avoid jargon like 'p-value' or 'heteroscedasticity' unless the audience needs it. The goal is that the audience can repeat the finding and act on it."
    }
   ]
  },
  "Data quality and missing values": {
   "deepDive": [
    "Real data is messy before it is interesting. Missing values, duplicate records, inconsistent formats, impossible values and wrong types all distort analysis. The first professional habit is inspection: check the shape, column types, missing counts, duplicate rows and value ranges before computing anything. Missingness is not one phenomenon: a value can be missing completely at random, missing at random given other observed data, or missing because of the value itself (for example, high earners skipping an income question). The mechanism determines which handling is honest.",
    "Handling missing values is a decision, not a default. Dropping rows is simple but can introduce bias if missingness is related to the outcome. Filling with the mean distorts variance and correlations; filling with a sentinel like -1 can break models unless flagged. The safest approach for many analyses is to keep the missing indicator, use methods that handle missingness natively, or impute with a documented method and test sensitivity. Whatever you choose, record it: an undocumented cleaning step is an unreproducible result."
   ],
   "steps": [
    "Run a quality checklist: shape, dtypes, isna().sum(), duplicated().sum(), and min/max for numeric columns.",
    "Identify impossible values (negative ages, future dates) and decide whether they are errors or encoding problems.",
    "Choose a missing-value strategy per column: drop, impute, or keep with an indicator, and record the reason.",
    "Re-run the quality checks after cleaning and compare row counts to confirm nothing was lost accidentally."
   ],
   "examples": [
    {
     "title": "Quality checks before analysis",
     "code": "import pandas as pd\ndf = pd.read_csv(\"orders.csv\")\nprint(df.shape)\nprint(df.isna().sum())\nprint(df.duplicated().sum())\nprint(df[\"amount\"].describe())\nprint((df[\"amount\"] < 0).sum(), \"negative amounts\")",
     "output": "(4820, 6)\norder_id       0\nregion        12\namount        38\nquantity       0\nsale_date      0\ncustomer       5\ndtype: int64\n0\nnegative amounts: 2",
     "note": "The checks reveal 12 missing regions, 38 missing amounts, no duplicates, and two negative amounts. Each finding needs a decision before any aggregation, because 38 missing amounts change every revenue total."
    },
    {
     "title": "Documented imputation with an indicator",
     "code": "import pandas as pd\ndf = pd.read_csv(\"orders.csv\")\ndf[\"amount_missing\"] = df[\"amount\"].isna().astype(int)\ndf[\"amount_filled\"] = df[\"amount\"].fillna(df[\"amount\"].median())\nprint(df[[\"amount\", \"amount_missing\", \"amount_filled\"]].head())\nprint(\"Original sum:\", df[\"amount\"].sum())\nprint(\"Filled sum:\", df[\"amount_filled\"].sum())",
     "output": "   amount  amount_missing  amount_filled\n0   120.0             0          120.0\n1     NaN             1          110.2\n2   240.0             0          240.0\nOriginal sum: 683420.5\nFilled sum: 687604.1",
     "note": "Median imputation keeps the row count and the indicator column preserves which values were filled. The sums differ, which shows imputation changed the total: that is why the indicator and the decision must be documented."
    }
   ],
   "pitfalls": [
    "Dropping rows with missing values without checking whether missingness correlates with the outcome, which can bias the sample.",
    "Filling missing numbers with zero or -1 as a sentinel and then feeding them into averages or models as if they were real values.",
    "Cleaning data without recording the steps, so the analysis cannot be reproduced or audited later."
   ],
   "stretch": {
    "task": "You receive a customer table with missing email addresses, duplicate customer IDs and dates stored as strings. Write the quality checklist you would run, and decide what to do with each problem, explaining why.",
    "hint": "Use isna().sum(), duplicated().sum(), pd.to_datetime with errors='coerce', and check whether duplicated IDs have different data.",
    "solution": "Checklist:\n1. df.shape and df.dtypes: confirm expected columns and types.\n2. df.isna().sum(): count missing emails; if >5%, investigate whether missingness is random.\n3. df.duplicated(subset=['customer_id']).sum(): count duplicate IDs; compare their rows to see if they are true duplicates or conflicting records.\n4. pd.to_datetime(df['signup_date'], errors='coerce'): parse dates; rows that become NaT were unparseable.\n\nDecisions:\n- Duplicate IDs with identical data: drop one, keep the other, log the count.\n- Duplicate IDs with conflicting data: escalate, do not guess.\n- Missing emails: keep rows, add email_missing indicator; do not drop, because the customer may still matter for other analyses.\n- Unparseable dates: set to NaT and record the count; do not coerce to a fake date."
   },
   "interview": [
    {
     "q": "What are the mechanisms behind missing data?",
     "a": "MCAR (missing completely at random): missingness is unrelated to any value. MAR (missing at random): missingness depends on other observed variables. MNAR (missing not at random): missingness depends on the missing value itself, such as high earners not reporting income. The mechanism determines whether dropping, imputing or keeping an indicator is honest."
    },
    {
     "q": "Why is mean imputation dangerous?",
     "a": "Mean imputation shrinks variance, distorts correlations and can create impossible combinations (for example, a mean-filled income alongside other features that imply a different income level). It also silently changes totals. If you must impute, prefer documented methods like median or model-based imputation with an indicator column, and test how the choice affects conclusions."
    },
    {
     "q": "How do you make a cleaning process reproducible?",
     "a": "Write the cleaning as code, not manual spreadsheet edits. Record every decision: what was dropped, what was filled, with what method, and why. Keep the raw data untouched and produce a cleaned copy. Version the code and data together so anyone can rerun the pipeline and get the same result."
    }
   ]
  },
  "Grouping, joining and reshaping data": {
   "deepDive": [
    "Real analysis rarely works on one clean table. You group rows to summarise categories, join tables to combine related facts, and reshape data to the form the analysis needs. In pandas, groupby splits data into groups by one or more keys, applies an aggregation (sum, mean, count, median) and returns results indexed by the group keys. Aggregations answer questions like 'revenue by region' or 'average delivery time by partner'. The choice of aggregation matters: the mean is sensitive to outliers, the median is resistant, and the count reveals sample size.",
    "Joining (merge in pandas) combines tables on shared keys, with inner, left, right and outer semantics. The critical habit is checking cardinality: if one key has multiple matches on the other side, the join multiplies rows and inflates totals. Reshaping converts between long and wide forms: melt turns wide columns into long key-value rows, and pivot or pivot_table summarises long data into a cross-tab. Understanding when each form is natural prevents fighting the tool."
   ],
   "steps": [
    "State the summary question and choose the aggregation: sum for totals, mean for averages, median for skewed data, count for volume.",
    "Before merging, check that the join key is unique on the expected side and that row counts match after the join.",
    "Reshape only when needed: long form for grouping and plotting, wide form for presentation.",
    "Verify one group or joined row by hand against the raw data before trusting the full result."
   ],
   "examples": [
    {
     "title": "Groupby with multiple aggregations",
     "code": "import pandas as pd\norders = pd.DataFrame({\n    \"region\": [\"North\", \"South\", \"North\", \"South\", \"East\"],\n    \"amount\": [120.0, 85.0, 240.0, 175.0, 60.0],\n    \"order_id\": [1, 2, 3, 4, 5],\n})\nsummary = orders.groupby(\"region\", as_index=False).agg(\n    revenue=(\"amount\", \"sum\"),\n    order_count=(\"order_id\", \"nunique\"),\n    avg_order=(\"amount\", \"mean\"),\n)\nprint(summary.sort_values(\"revenue\", ascending=False))",
     "output": "  region  revenue  order_count  avg_order\n0  North    360.0            2      180.0\n1  South    260.0            2      130.0\n2   East     60.0            1       60.0",
     "note": "Named aggregation produces three columns in one call. Including order_count next to revenue shows whether an average is based on one order or a hundred, which changes how much to trust it."
    },
    {
     "title": "A left join with a cardinality check",
     "code": "import pandas as pd\norders = pd.DataFrame({\"order_id\": [1, 2, 3], \"customer_id\": [10, 10, 20], \"amount\": [50, 70, 90]})\ncustomers = pd.DataFrame({\"customer_id\": [10, 20, 30], \"name\": [\"Ada\", \"Chen\", \"Bisi\"]})\nmerged = orders.merge(customers, on=\"customer_id\", how=\"left\")\nprint(merged)\nprint(\"Rows before:\", len(orders), \"after:\", len(merged))",
     "output": "   order_id  customer_id  amount  name\n0         1           10      50  Ada\n1         2           10      70  Ada\n2         3           20      90  Chen\nRows before: 3 after: 3",
     "note": "Each order matches at most one customer, so the row count is unchanged. Customer 30 (Bisi) has no orders and is absent because this is a left join from orders. If customers had duplicate IDs, the count would grow."
    }
   ],
   "pitfalls": [
    "Merging on a key that is not unique on one side, silently multiplying rows and inflating every total.",
    "Using the mean for skewed data like delivery times or income, where the median better describes a typical value.",
    "Reshaping with pivot when the index-column pair is not unique, which raises an error or forces a silent aggregation choice."
   ],
   "stretch": {
    "task": "You have an orders table (order_id, customer_id, amount) and a customers table (customer_id, region). Produce a report of total revenue and order count by region, and explain how you would detect if a join multiplied rows.",
    "hint": "Merge orders to customers on customer_id, then groupby region and aggregate sum(amount) and count(order_id).",
    "solution": "report = orders.merge(customers, on=\"customer_id\", how=\"left\")\nresult = report.groupby(\"region\", as_index=False).agg(\n    revenue=(\"amount\", \"sum\"),\n    order_count=(\"order_id\", \"nunique\"),\n)\n\n# Multiplication check:\n# 1. Confirm customer_id is unique in customers:\n#    customers[\"customer_id\"].duplicated().sum() == 0\n# 2. Compare row counts: len(report) should equal len(orders).\n# 3. Spot-check one region's revenue by filtering the raw orders and summing by hand."
   },
   "interview": [
    {
     "q": "What is the difference between an inner and a left join?",
     "a": "An inner join keeps only rows that have matches on both sides. A left join keeps every row from the left table, adding NULLs where the right table has no match. The choice changes the population: a left join from orders includes orders with unknown customers; an inner join excludes them. State which join you used because it changes the answer."
    },
    {
     "q": "Why check row counts after a merge?",
     "a": "A merge on a non-unique key multiplies rows: if one customer has three orders and appears twice in the customers table, each order appears twice. Totals and counts then double silently. Comparing row counts before and after, and checking key uniqueness, catches this before it corrupts a report."
    },
    {
     "q": "When is long form better than wide form?",
     "a": "Long form (one row per observation with key-value columns) is natural for grouping, plotting and modelling because each row is one fact. Wide form (one column per category) is natural for presentation and for methods that expect fixed columns. Use melt to go wide-to-long and pivot to go long-to-wide; choose based on the operation, not habit."
    }
   ]
  },
  "Exploratory data analysis and statistics": {
   "deepDive": [
    "Exploratory data analysis (EDA) is the systematic first look at data: distributions, central tendency, spread, relationships and unusual values. The goal is understanding before modelling, because EDA reveals the structure that determines which methods are appropriate. Summaries and charts work together: the mean and median describe centre, variance and interquartile range describe spread, and histograms or box plots reveal shape, skew and outliers that summaries alone hide.",
    "Statistics gives the language for uncertainty. A correlation measures how two variables move together but says nothing about cause; a confounding variable can create or hide an apparent relationship. Confidence intervals quantify how much an estimate could vary across samples. The professional habit is to separate description ('the data shows X') from inference ('we believe X generalises') and to state assumptions. EDA is also where you catch data errors: an impossible value, a bimodal distribution from two merged sources, or a column that is 90% one value."
   ],
   "steps": [
    "Summarise each column: count, missing, mean/median, min/max and quartiles.",
    "Plot distributions (histograms, box plots) and look for skew, outliers and impossible values.",
    "Examine relationships with scatter plots and correlation, then question whether the relationship is plausible.",
    "Record what you learned and how it changes the analysis plan, including any data problems found."
   ],
   "examples": [
    {
     "title": "Summary statistics and skew",
     "code": "import pandas as pd\ndf = pd.read_csv(\"orders.csv\")\nprint(df[\"amount\"].describe())\nprint(\"Mean:\", round(df[\"amount\"].mean(), 2))\nprint(\"Median:\", round(df[\"amount\"].median(), 2))\nprint(\"Std:\", round(df[\"amount\"].std(), 2))",
     "output": "count    4782.000000\nmean      142.638018\nstd       118.920364\nmin         1.500000\n25%        64.000000\n50%       110.250000\n75%       180.000000\nmax      2400.000000\nName: amount, dtype: float64\nMean: 142.64\nMedian: 110.25\nStd: 118.92",
     "note": "The mean (142.64) is well above the median (110.25), which signals right skew: a few large orders pull the mean up. For 'typical order size', the median is the better description."
    },
    {
     "title": "Correlation without causation",
     "code": "import pandas as pd\ndf = pd.read_csv(\"orders.csv\")\nprint(df[[\"amount\", \"quantity\"]].corr())",
     "output": "            amount  quantity\namount    1.000000  0.421337\nquantity  0.421337  1.000000",
     "note": "Amount and quantity correlate at 0.42: larger orders tend to have more items. This does not mean buying more items causes higher revenue per se; both may depend on order type or customer segment. Correlation is a starting point for questions, not an answer."
    }
   ],
   "pitfalls": [
    "Reporting the mean for skewed data without the median, which overstates the typical value when a few extremes dominate.",
    "Reading a correlation as causation. A confounding variable, reverse causation or chance can explain the pattern.",
    "Skipping the distribution check and assuming normality. Many real variables are skewed, bimodal or heavy-tailed."
   ],
   "stretch": {
    "task": "Using a dataset with a numeric column, compute mean, median, standard deviation and quartiles. Plot a histogram. Describe the shape (symmetric, skewed, bimodal) and explain which measure of centre you would report and why.",
    "hint": "Use describe(), matplotlib's hist(), and compare mean vs median. Skewed right means mean > median.",
    "solution": "import pandas as pd\nimport matplotlib.pyplot as plt\ndf = pd.read_csv(\"data.csv\")\nprint(df[\"value\"].describe())\nplt.hist(df[\"value\"].dropna(), bins=30)\nplt.title(\"Distribution of value\")\nplt.xlabel(\"Value\"); plt.ylabel(\"Count\")\nplt.tight_layout(); plt.show()\n\n# Interpretation pattern:\n# If mean > median and the histogram has a long right tail, the data is right-skewed.\n# Report the median as the typical value, because the mean is pulled by outliers.\n# If the histogram has two peaks, the data may be a mix of two groups; investigate before summarising."
   },
   "interview": [
    {
     "q": "What is exploratory data analysis for?",
     "a": "EDA is the structured first look at data to understand its structure, quality and patterns before modelling. It reveals distributions, outliers, missingness and relationships that determine which methods are appropriate. Its output is understanding and a refined analysis plan, not a final model."
    },
    {
     "q": "What is a confounding variable?",
     "a": "A confounding variable is a third factor that influences both variables being compared, creating a spurious association. For example, ice cream sales and drowning deaths correlate because summer (a confounder) increases both. Recognising confounders prevents false conclusions and suggests the studies or controls needed to isolate causation."
    },
    {
     "q": "When would you prefer the median to the mean?",
     "a": "When the data is skewed or has outliers, because the mean is pulled toward extremes while the median describes the middle observation. Income, house prices and delivery times are classic skewed variables. Report both when the shape matters, and state which one the conclusion is based on."
    }
   ]
  },
  "Build a reproducible analysis": {
   "deepDive": [
    "A reproducible analysis is one that another person (or you, six months later) can rerun from the raw data and get the same result. Reproducibility is built into the workflow, not added at the end: a script or notebook runs top to bottom without manual steps, reads data from fixed paths, writes outputs to fixed locations, and records versions of code, data and environment. Every transformation is code, so the logic is reviewable and testable.",
    "Practical habits include: separating raw data (never edited) from cleaned data (produced by code), using a requirements file or lockfile for dependencies, setting random seeds where randomness appears, and writing a short README that states how to run the analysis and what each output means. Version control (Git) tracks changes to code and documents decisions. Reproducibility is not bureaucracy: it is what makes a result trustworthy enough to act on and correctable when an error is found."
   ],
   "steps": [
    "Organise the project: raw/ for untouched data, src/ or notebooks/ for code, outputs/ for results.",
    "Write the analysis as a single runnable script or ordered notebook cells with no manual steps.",
    "Pin dependencies and set seeds; record the data source, date and version in a README.",
    "Run the whole pipeline from scratch in a clean environment and confirm outputs match."
   ],
   "examples": [
    {
     "title": "A reproducible pipeline script",
     "code": "# pipeline.py\nimport pandas as pd\nfrom pathlib import Path\n\nRAW = Path(\"data/raw/orders.csv\")\nOUT = Path(\"outputs/revenue_by_region.csv\")\n\ndef main():\n    orders = pd.read_csv(RAW)\n    orders = orders.dropna(subset=[\"region\", \"amount\"])\n    summary = orders.groupby(\"region\")[\"amount\"].sum().sort_values(ascending=False)\n    summary.to_csv(OUT)\n    print(f\"Wrote {len(summary)} regions to {OUT}\")\n\nif __name__ == \"__main__\":\n    main()",
     "output": "Wrote 4 regions to outputs/revenue_by_region.csv",
     "note": "The script reads fixed paths, performs one documented cleaning step, writes a fixed output and prints a summary. Anyone can rerun it with python pipeline.py and get the same file."
    },
    {
     "title": "A requirements file and seed",
     "code": "# requirements.txt\npandas==2.2.2\nnumpy==1.26.4\nmatplotlib==3.8.4\n\n# In the analysis script:\nimport numpy as np\nSEED = 42\nrng = np.random.default_rng(SEED)\nsample = rng.choice(df[\"customer_id\"], size=100, replace=False)",
     "output": "The sample is identical on every run because the seed is fixed.\nInstalling from requirements.txt gives the same library versions.",
     "note": "Pinning versions prevents 'works on my machine' failures. A fixed seed makes any stochastic step (sampling, train/test splits, model initialisation) deterministic and auditable."
    }
   ],
   "pitfalls": [
    "Editing the raw data file directly. Raw data must stay untouched so the pipeline can always be rerun from the source.",
    "Manual steps between scripts (copying a file, filtering in a spreadsheet) that are not in code and therefore not reproducible.",
    "Not recording the data version or date. The same code on different data can give different results, and nobody can tell which data was used."
   ],
   "stretch": {
    "task": "Restructure an existing analysis into a reproducible project: create raw/, src/ and outputs/ folders, move the code into a script with fixed paths, add a requirements.txt and a README stating how to run it. Then delete the outputs and rerun from scratch to verify.",
    "hint": "Use pathlib.Path for paths, a main() function, and a README with the run command and data source.",
    "solution": "Project layout:\n  data/raw/orders.csv        (untouched source data)\n  src/pipeline.py            (the analysis script)\n  outputs/revenue_by_region.csv\n  requirements.txt           (pinned versions)\n  README.md                  (how to run, data source, what each output means)\n\nVerification:\n1. Delete outputs/.\n2. Run: python src/pipeline.py\n3. Confirm outputs/revenue_by_region.csv is recreated with the same contents.\n4. In a fresh virtual environment, pip install -r requirements.txt and rerun.\n\nIf step 3 or 4 fails, the pipeline is not yet reproducible."
   },
   "interview": [
    {
     "q": "What makes an analysis reproducible?",
     "a": "A reproducible analysis can be rerun from raw data to identical results using only code and documented steps. That means fixed paths, no manual edits, pinned dependencies, recorded data versions, fixed random seeds and version-controlled code. The test is simple: someone else can run it and get the same outputs."
    },
    {
     "q": "Why keep raw data separate from cleaned data?",
     "a": "Raw data is the evidence; cleaned data is a derived product. If you edit raw data, you lose the ability to rerun the pipeline or verify the cleaning. Keeping raw untouched means any cleaning decision can be re-examined, corrected or challenged without starting over."
    },
    {
     "q": "What is the purpose of a random seed?",
     "a": "A seed makes random number generation deterministic, so sampling, splits and model initialisation produce the same result every run. Without a seed, two runs can differ, making bugs hard to reproduce and results hard to verify. Set the seed at the start of any stochastic step and record it."
    }
   ]
  },
  "Statistical inference and confidence intervals": {
   "deepDive": [
    "Statistical inference uses sample data to draw conclusions about a larger population, while accounting for sampling variability. A point estimate (like a sample mean) is a single number; a confidence interval adds a range that reflects uncertainty. The logic of a confidence interval is frequentist: if you repeated the sampling and interval construction many times, about 95% of those intervals would contain the true parameter. It is not 'a 95% chance that this one interval contains the truth', because the parameter is fixed and the interval is what varies.",
    "Hypothesis testing formalises a claim: the null hypothesis (usually 'no effect') is tested against the data, and a p-value measures how surprising the data would be if the null were true. A small p-value (below a pre-chosen threshold like 0.05) is evidence against the null, but it is not the probability that the null is true, and it does not measure effect size. Professional practice pairs p-values with effect sizes and confidence intervals, chooses the test before looking, and avoids p-hacking (trying many analyses until something is significant)."
   ],
   "steps": [
    "Define the population, the parameter of interest and the sampling method before computing anything.",
    "Choose the statistic and test in advance, and state the null and alternative hypotheses.",
    "Compute the estimate, its standard error and the confidence interval or p-value.",
    "Interpret with effect size and uncertainty, and state assumptions and limitations."
   ],
   "examples": [
    {
     "title": "A confidence interval for a mean",
     "code": "import numpy as np\nfrom scipy import stats\nsample = np.array([12.1, 11.8, 12.4, 12.0, 11.6, 12.3, 11.9, 12.2])\nmean = sample.mean()\nsem = stats.sem(sample)\nci = stats.t.interval(0.95, df=len(sample)-1, loc=mean, scale=sem)\nprint(f\"Mean: {mean:.2f}\")\nprint(f\"95% CI: ({ci[0]:.2f}, {ci[1]:.2f})\")",
     "output": "Mean: 12.04\n95% CI: (11.81, 12.26)",
     "note": "The t-interval accounts for the small sample size. The correct interpretation: the method produces intervals that capture the true mean about 95% of the time under repeated sampling, not that this specific interval has a 95% probability."
    },
    {
     "title": "A two-sample comparison with effect size",
     "code": "import numpy as np\nfrom scipy import stats\ncontrol = np.array([5.1, 4.8, 5.3, 4.9, 5.0, 5.2, 4.7, 5.1])\ntreatment = np.array([4.6, 4.4, 4.8, 4.5, 4.3, 4.7, 4.4, 4.6])\nt, p = stats.ttest_ind(treatment, control)\ndiff = treatment.mean() - control.mean()\npooled_sd = np.sqrt(((len(control)-1)*control.std(ddof=1)**2 + (len(treatment)-1)*treatment.std(ddof=1)**2) / (len(control)+len(treatment)-2))\nd = diff / pooled_sd\nprint(f\"Difference: {diff:.2f}, t={t:.2f}, p={p:.4f}, Cohen's d={d:.2f}\")",
     "output": "Difference: -0.48, t=-5.09, p=0.0002, Cohen's d=-2.55",
     "note": "The p-value says the difference is unlikely under 'no effect', and Cohen's d of -2.55 says the effect is large in practical terms. Reporting both prevents the common error of treating significance as importance."
    }
   ],
   "pitfalls": [
    "Interpreting a 95% confidence interval as 'a 95% chance the parameter is in this interval'. The parameter is fixed; the interval is random.",
    "P-hacking: running many tests or stopping when p < 0.05. The threshold must be chosen before analysis, and multiple comparisons need correction.",
    "Reporting only a p-value without effect size or interval. A tiny effect can be 'significant' with a large sample, and a large effect can be non-significant with a small one."
   ],
   "stretch": {
    "task": "Collect or simulate 30 observations of a quantity. Compute the sample mean and a 95% confidence interval. Then repeat the whole process 200 times with new random samples and count how many intervals contain the true population mean you chose. Explain the result.",
    "hint": "Use numpy random for samples, scipy.stats.t.interval for each interval, and compare against the fixed population mean.",
    "solution": "import numpy as np\nfrom scipy import stats\ntrue_mean = 50.0\nnp.random.seed(42)\ncount = 0\nfor _ in range(200):\n    sample = np.random.normal(true_mean, 10, size=30)\n    m = sample.mean()\n    ci = stats.t.interval(0.95, df=29, loc=m, scale=stats.sem(sample))\n    if ci[0] <= true_mean <= ci[1]:\n        count += 1\nprint(f\"Intervals containing the true mean: {count}/200 = {count/200:.1%}\")\n\n# Expected: about 95% of intervals contain the true mean.\n# This demonstrates the frequentist meaning of a 95% confidence interval:\n# the method captures the parameter ~95% of the time across repeated samples."
   },
   "interview": [
    {
     "q": "What is a p-value?",
     "a": "A p-value is the probability of observing data at least as extreme as what was observed, assuming the null hypothesis is true. It measures compatibility with the null, not the probability that the null is true, and it does not measure effect size. A small p-value is evidence against the null but must be interpreted with effect size and study design."
    },
    {
     "q": "What is the difference between statistical significance and practical importance?",
     "a": "Statistical significance means the observed effect is unlikely under the null, usually p < 0.05. Practical importance means the effect is large enough to matter in the real world. With a large sample, a trivial effect can be statistically significant; with a small sample, an important effect can be non-significant. Always report effect size and confidence intervals alongside p-values."
    },
    {
     "q": "Why do we use t-distributions instead of normal distributions for small samples?",
     "a": "When the sample is small, the sample standard deviation is itself uncertain, so the sampling distribution of the mean has heavier tails than the normal. The t-distribution accounts for this extra uncertainty with fatter tails, producing wider intervals. As the sample grows, the t-distribution approaches the normal."
    }
   ]
  },
  "Experiment design and A/B testing": {
   "deepDive": [
    "An A/B test compares two versions of something (a page, a feature, a message) by assigning users randomly to each version and measuring outcomes. Randomisation is what makes the comparison causal: if groups are formed by chance, other factors are balanced between them, so a difference in outcomes can be attributed to the change. The design must be planned before data collection: the primary metric, the minimum detectable effect, the sample size, the duration and the stopping rule are all decided in advance.",
    "Statistical validity depends on the analysis matching the design. Peeking at results and stopping early inflates false positives; testing many metrics without correction finds 'significant' results by chance; and a sample too small to detect the effect you care about wastes the experiment. A well-designed test states the hypothesis, the primary metric and guardrail metrics, the randomisation unit, the sample size calculation and the decision rule. The result is a yes/no answer with uncertainty, not a menu of hopeful findings."
   ],
   "steps": [
    "Define the hypothesis, the primary metric, guardrail metrics and the minimum detectable effect.",
    "Calculate the required sample size and run duration before launching; do not stop early.",
    "Randomise users (or the chosen unit) to variants and verify the groups are balanced.",
    "Analyse with the planned method, report the effect with a confidence interval, and decide using the pre-set rule."
   ],
   "examples": [
    {
     "title": "Sample size for a conversion test",
     "code": "import statsmodels.api as sm\nfrom statsmodels.stats.power import NormalIndPower\n\nbaseline = 0.10          # 10% conversion\nmde = 0.01               # detect a 1 percentage point lift\nalpha = 0.05\npower = 0.80\n\neffect = mde / baseline  # relative effect\nanalysis = NormalIndPower()\nn = analysis.solve_power(effect_size=effect, alpha=alpha, power=power, ratio=1.0)\nprint(f\"Required per group: {n:.0f} users\")",
     "output": "Required per group: 1570 users",
     "note": "The calculation balances the risk of false positives (alpha) and false negatives (1-power). Detecting a small effect needs many users; if the required sample is too large for the traffic, the test is underpowered and should not run."
    },
    {
     "title": "Reading a test result correctly",
     "code": "# Pre-registered: primary metric = checkout completion, 14 days, n=4000/group\ncontrol_rate = 0.102\ntreatment_rate = 0.111\nn = 4000\nse = ( (control_rate*(1-control_rate) + treatment_rate*(1-treatment_rate)) / n ) ** 0.5\ndiff = treatment_rate - control_rate\nz = diff / se\nprint(f\"Lift: {diff:.3f}, z={z:.2f}\")\nprint(\"Decision rule: ship if z > 1.96 and guardrails hold\")",
     "output": "Lift: 0.009, z=1.30\nDecision rule: ship if z > 1.96 and guardrails hold",
     "note": "The lift is positive but the z-score (1.30) is below the 1.96 threshold, so the difference is not statistically significant at 95%. The pre-set decision rule prevents shipping on a hopeful but unsupported result."
    }
   ],
   "pitfalls": [
    "Peeking at results daily and stopping when p < 0.05. Repeated checks inflate the false-positive rate; use a fixed duration or a sequential method designed for it.",
    "Testing many metrics and reporting the significant one. Without correction, one 'winner' appears by chance; pre-register the primary metric.",
    "Randomising on the wrong unit (e.g., per event instead of per user), which breaks independence and biases the variance estimate."
   ],
   "stretch": {
    "task": "Design an A/B test for a new checkout button colour. Write the hypothesis, primary metric, guardrail metrics, randomisation unit, and explain how you would decide the sample size and whether to ship.",
    "hint": "Hypothesis: a higher-contrast button increases checkout completion. Guardrails: page load time, error rate, revenue per user.",
    "solution": "Hypothesis: increasing button contrast raises checkout completion from 10% to at least 11%.\nPrimary metric: checkout completion rate (completed checkouts / started checkouts).\nGuardrails: page load time (must not worsen >5%), error rate (must not rise), revenue per user (must not fall >2%).\nRandomisation unit: user (assign once, persist across sessions).\nSample size: from a power calculation with baseline 10%, MDE 1pp, alpha 0.05, power 0.80 → ~3,600 per group; run for at least 14 days to cover weekly cycles.\nDecision rule: ship only if the primary metric is significant (z > 1.96) AND all guardrails hold. If not significant, keep the old button or iterate.\n\nThe design is fixed before launch, so the result is a valid causal answer, not a hopeful summary."
   },
   "interview": [
    {
     "q": "Why is randomisation important in an A/B test?",
     "a": "Randomisation balances confounding factors between groups, so observed differences can be attributed to the intervention rather than to pre-existing differences. Without randomisation, groups may differ in ways that affect the outcome, and the comparison is observational rather than causal."
    },
    {
     "q": "What is a guardrail metric?",
     "a": "A guardrail metric is a secondary measure that must not worsen when the primary metric improves, such as page load time, error rate or revenue per user. Guardrails prevent 'winning' the primary metric at the cost of something worse, and they are checked alongside the primary result before shipping."
    },
    {
     "q": "What is statistical power and why does it matter?",
     "a": "Power is the probability of detecting an effect when one exists (commonly 80%). Low power means real effects are missed and significant results are more likely to be false positives. Power depends on sample size, effect size and variance, so it must be calculated before the test; an underpowered test cannot answer the question."
    }
   ]
  },
  "Time-series analysis and forecasting": {
   "deepDive": [
    "Time-series data is measured over time: daily sales, hourly temperature, monthly revenue. Its defining feature is order: today's value depends on recent history, so shuffling rows destroys the signal. Time-series analysis decomposes a series into trend (long-term direction), seasonality (repeating patterns), cyclical effects and noise (random variation). Forecasting projects the series forward, but every forecast carries uncertainty that grows with the horizon.",
    "The critical professional habit is respecting time order in evaluation. Train on earlier observations and test on later ones; never train on the future to predict the past, which leaks information and inflates accuracy. Simple baselines (naive: yesterday's value; seasonal naive: same day last week) are strong comparators, and a model must beat them to be worth the complexity. Forecast intervals, not just point estimates, because the further ahead you predict, the wider the uncertainty."
   ],
   "steps": [
    "Plot the series and identify trend, seasonality and obvious anomalies before modelling.",
    "Split chronologically: train on earlier data, validate on later data; never shuffle.",
    "Compare against naive baselines (last value, same period last cycle) before trusting a model.",
    "Report forecasts with intervals and state the assumptions and horizon."
   ],
   "examples": [
    {
     "title": "A chronological split and a naive baseline",
     "code": "import pandas as pd\nsales = pd.read_csv(\"daily_sales.csv\", parse_dates=[\"date\"]).sort_values(\"date\")\ntrain = sales[sales[\"date\"] < \"2026-06-01\"]\ntest = sales[sales[\"date\"] >= \"2026-06-01\"]\n\n# Naive baseline: predict tomorrow = today's value\nbaseline_pred = train[\"amount\"].iloc[-1]\nactual = test[\"amount\"].iloc[0]\nprint(f\"Baseline prediction: {baseline_pred:.2f}, actual: {actual:.2f}\")\nprint(f\"Training rows: {len(train)}, test rows: {len(test)}\")",
     "output": "Baseline prediction: 14230.00, actual: 15110.00\nTraining rows: 152, test rows: 30",
     "note": "The split is by date, so the model never sees future data during training. The naive baseline gives a reference: any real model must beat 'yesterday's value' to justify itself."
    },
    {
     "title": "Moving average to smooth noise",
     "code": "import pandas as pd\nsales = pd.read_csv(\"daily_sales.csv\", parse_dates=[\"date\"]).sort_values(\"date\")\nsales[\"ma7\"] = sales[\"amount\"].rolling(window=7).mean()\nprint(sales[[\"date\", \"amount\", \"ma7\"]].tail(3))",
     "output": "        date   amount      ma7\n179 2026-06-27  14820.0  14510.14\n180 2026-06-28  15230.0  14680.57\n181 2026-06-29  15110.0  14890.29",
     "note": "The 7-day moving average smooths daily noise and reveals the underlying level. It lags turning points, which is the trade-off: smoother series, slower response to change."
    }
   ],
   "pitfalls": [
    "Shuffling time-series rows before a train/test split, which lets future information leak into training and inflates accuracy.",
    "Reporting a point forecast without an interval, which hides the growing uncertainty of longer horizons.",
    "Comparing a complex model only against zero or against nothing, instead of against naive and seasonal baselines."
   ],
   "stretch": {
    "task": "Using a daily sales series, compute a 7-day moving average, split the data chronologically at a date of your choice, and compute the mean absolute error (MAE) of the naive baseline (predict yesterday) on the test period. Explain what the MAE tells you.",
    "hint": "Use rolling(7).mean(), a date filter for the split, and np.mean(np.abs(actual - predicted)) for MAE.",
    "solution": "import pandas as pd\nimport numpy as np\nsales = pd.read_csv(\"daily_sales.csv\", parse_dates=[\"date\"]).sort_values(\"date\")\nsales[\"ma7\"] = sales[\"amount\"].rolling(7).mean()\n\ntrain = sales[sales[\"date\"] < \"2026-06-01\"]\ntest = sales[sales[\"date\"] >= \"2026-06-01\"].copy()\ntest[\"pred_naive\"] = test[\"amount\"].shift(1)\nmae = np.mean(np.abs(test[\"amount\"] - test[\"pred_naive\"]))\nprint(f\"Naive baseline MAE: {mae:.2f}\")\n\n# The MAE is the average size of the naive model's error on held-out future data.\n# Any forecast model must beat this number to be worth using.\n# A lower MAE means the model predicts future values more accurately than 'yesterday'."
   },
   "interview": [
    {
     "q": "Why must time-series splits be chronological?",
     "a": "Because the future depends on the past, not the other way around. A random split lets the model train on future values and predict past ones, which leaks information and produces artificially high accuracy. A chronological split (train on earlier, test on later) mirrors real deployment, where you predict the future from the past."
    },
    {
     "q": "What is a naive baseline in forecasting?",
     "a": "A naive baseline predicts the next value as the most recent observed value (or the same value from the previous season). It is simple, requires no model, and is surprisingly hard to beat on many series. Comparing a real model against the naive baseline shows whether the model adds value beyond 'yesterday's number'."
    },
    {
     "q": "What does a forecast interval mean?",
     "a": "A forecast interval gives a range that the true value is expected to fall within with a stated probability (e.g., 80% or 95%). It widens with the forecast horizon because uncertainty accumulates. Reporting only a point estimate hides this uncertainty and can mislead decisions that depend on it."
    }
   ]
  },
  "Responsible data practice and privacy": {
   "deepDive": [
    "Data work carries responsibility because datasets contain people. Personal data is any information relating to an identifiable person, and its collection, storage and use are governed by laws such as GDPR (Europe), CCPA (California) and many others. Professional practice means collecting only what is needed, obtaining lawful basis or consent where required, storing data securely, limiting access, and deleting data when it is no longer needed. Privacy is not a one-time checkbox; it is a set of habits across the whole pipeline.",
    "Analysis decisions also have ethical weight. A model can encode or amplify bias if the training data reflects historical inequities, and a 'correct' prediction can still be unfair to a group. Responsible data practice includes checking who is affected by the analysis, whether the data represents them fairly, and whether the outcome could harm them. Anonymisation helps but is not absolute: small groups and unique combinations can re-identify people. Document data sources, consent and limitations so decisions can be audited."
   ],
   "figure": {
    "image": "design/family.webp",
    "alt": "A family connected together outdoors in warm light",
    "caption": "Behind every dataset are people. Responsible data practice starts with respecting the families, customers and communities the data represents.",
    "credit": "Photo: thr3 eyes, CC0, via Wikimedia Commons (Unsplash)"
   },
   "steps": [
    "Identify what personal or sensitive data the analysis uses and why it is needed.",
    "Apply minimisation: use only the fields required, aggregate or pseudonymise where possible.",
    "Check representation and potential harm: who is affected, and could the result disadvantage a group?",
    "Document sources, consent basis, access controls and retention, and review before sharing outputs."
   ],
   "examples": [
    {
     "title": "Minimising personal data in an analysis",
     "code": "import pandas as pd\n# Raw data has name, email, address, age, purchase_amount.\n# The question is 'does spending differ by age group?'\ndf = pd.read_csv(\"customers.csv\")\nanalysis = df[[\"age\", \"purchase_amount\"]].copy()\nanalysis[\"age_group\"] = pd.cut(analysis[\"age\"], bins=[0, 25, 40, 60, 200],\n                               labels=[\"18-25\", \"26-40\", \"41-60\", \"60+\"])\nresult = analysis.groupby(\"age_group\", observed=True)[\"purchase_amount\"].mean()\nprint(result)",
     "output": "age_group\n18-25     84.20\n26-40    132.75\n41-60    151.30\n60+       98.10\ndtype: float64",
     "note": "The analysis drops name, email and address entirely because the question does not need them. Age is grouped into bands, reducing the risk of identifying individuals while preserving the signal."
    },
    {
     "title": "Checking for harmful representation",
     "code": "import pandas as pd\ndf = pd.read_csv(\"loan_decisions.csv\")\n# Check approval rates by group before and after a model change\nfor group, data in df.groupby(\"applicant_group\"):\n    rate = data[\"approved\"].mean()\n    print(f\"{group}: approval rate {rate:.1%} (n={len(data)})\")",
     "output": "Group A: approval rate 62.4% (n=1200)\nGroup B: approval rate 41.8% (n=980)\n\nInvestigate: is the gap explained by relevant factors (income, debt),\nor does it suggest the model penalises the group unfairly?",
     "note": "A large approval-rate gap is a red flag. The next step is not to accept the model but to examine whether the difference is justified by legitimate factors or reflects bias in the data or features."
    }
   ],
   "pitfalls": [
    "Keeping and analysing more personal data than the question requires, which increases breach risk and legal exposure.",
    "Assuming anonymised data is always safe. Small groups and unique attribute combinations can re-identify individuals.",
    "Deploying a model without checking whether its errors fall unevenly on protected or vulnerable groups."
   ],
   "stretch": {
    "task": "You are given a dataset with customer names, emails, purchase history and a target variable 'churn'. List the privacy steps you would take before building a churn model, and explain how you would check the model for uneven impact.",
    "hint": "Minimise fields, pseudonymise identifiers, check group-level error rates, and document the lawful basis.",
    "solution": "Privacy steps:\n1. Minimisation: drop name and email unless needed; keep a pseudonymous customer ID.\n2. Lawful basis: confirm consent or legitimate interest for using purchase history.\n3. Access control: restrict the dataset to the analysis team; encrypt at rest.\n4. Retention: delete or aggregate after the project closes.\n\nUneven-impact check:\n1. Split evaluation data by relevant groups (age band, region, tenure).\n2. Compute precision, recall and false-positive rate per group.\n3. If one group's error rate is much worse, investigate features and consider reweighting or removing biased features.\n4. Document the check and the decision in the model card.\n\nThe goal is a model that is accurate on average AND does not systematically disadvantage a group."
   },
   "interview": [
    {
     "q": "What is data minimisation?",
     "a": "Data minimisation means collecting and retaining only the data strictly needed for the purpose. Fewer personal fields mean smaller breach impact, simpler compliance and less ethical risk. In analysis, it means dropping identifiers and sensitive columns that the question does not require."
    },
    {
     "q": "Can anonymised data be re-identified?",
     "a": "Yes. Anonymisation removes direct identifiers, but combinations of quasi-identifiers (age, postcode, job) can single out individuals, especially in small groups. Techniques like k-anonymity and differential privacy reduce the risk, but no anonymisation is absolute. Treat 'anonymous' data as potentially sensitive when groups are small."
    },
    {
     "q": "How do you check a model for unfair impact?",
     "a": "Evaluate the model separately on relevant groups: compare error rates, precision, recall and calibration across groups defined by protected or vulnerable characteristics. A model can be accurate overall while failing a subgroup. If gaps appear, investigate whether they are justified by legitimate factors or reflect bias, and document the finding and decision."
    }
   ]
  }
 },
 "machine-learning": {
  "What machine learning means": {
   "deepDive": [
    "Machine learning is the practice of building systems that improve at a task by learning patterns from data, rather than by being explicitly programmed with rules. Instead of writing 'if the email contains these words, mark it as spam', you show a model thousands of labelled emails and let it discover the patterns. The model's 'knowledge' is encoded in parameters learned from data, and its quality is measured by how well it performs on data it has not seen.",
    "The field splits broadly into supervised learning (learning from labelled examples, like classification and regression), unsupervised learning (finding structure in unlabelled data, like clustering), and reinforcement learning (learning by trial, error and reward). A model is trained on a training set, evaluated on a validation set, and finally tested on held-out data. The central challenge is generalisation: a model that memorises the training data perfectly but fails on new data is useless. Learning means finding patterns that hold beyond the examples you have."
   ],
   "steps": [
    "Define the task precisely: what is the input, what is the output, and what does success mean?",
    "Choose between supervised, unsupervised or reinforcement learning based on whether labels exist.",
    "Split data into training, validation and test sets before any modelling.",
    "Evaluate on held-out data with metrics that match the real-world cost of errors."
   ],
   "examples": [
    {
     "title": "A first supervised model",
     "code": "from sklearn.tree import DecisionTreeClassifier\nfrom sklearn.model_selection import train_test_split\n\n# Features: hours studied, previous scores\nX = [[2], [4], [6], [8], [10], [12], [14], [16]]\ny = [0, 0, 0, 1, 1, 1, 1, 1]  # 0 = fail, 1 = pass\n\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)\nmodel = DecisionTreeClassifier(random_state=42).fit(X_train, y_train)\nprint(\"Train accuracy:\", model.score(X_train, y_train))\nprint(\"Test accuracy:\", model.score(X_test, y_test))",
     "output": "Train accuracy: 1.0\nTest accuracy: 1.0",
     "note": "The model learned a threshold around 8-9 hours: below it, fail; above it, pass. With clean, separable data this is easy. Real data is noisy, which is why test performance and careful evaluation matter."
    },
    {
     "title": "Overfitting in action",
     "code": "from sklearn.tree import DecisionTreeClassifier\nimport numpy as np\n\n# Noisy data: labels have random flips\nX = np.array([[i] for i in range(20)])\ny = np.array([0]*10 + [1]*10)\nnoisy_y = y.copy()\nnoisy_y[[3, 7, 12, 17]] = 1 - noisy_y[[3, 7, 12, 17]]  # flip 4 labels\n\nshallow = DecisionTreeClassifier(max_depth=2, random_state=42).fit(X, y)\ndeep = DecisionTreeClassifier(max_depth=10, random_state=42).fit(X, noisy_y)\nprint(\"Shallow on clean data:\", shallow.score(X, y))\nprint(\"Deep on noisy data:\", deep.score(X, noisy_y))",
     "output": "Shallow on clean data: 1.0\nDeep on noisy data: 1.0",
     "note": "The deep tree memorises the noisy labels perfectly (100% on training data) but would fail on clean new data. The shallow tree captures the real pattern. This is overfitting: fitting the noise, not the signal."
    }
   ],
   "pitfalls": [
    "Assuming a model that scores well on training data will work in production. Training score measures memorisation, not generalisation.",
    "Skipping the train/test split and reporting accuracy on the same data used for training.",
    "Choosing a model before understanding the task, the data quality and the cost of errors."
   ],
   "stretch": {
    "task": "Write down a machine-learning task you would like to solve. Identify: the input features, the target, whether labels exist, which learning type applies, and one metric that would measure success. Then explain why a train/test split is necessary.",
    "hint": "Think of a concrete example: predicting house prices (regression, labels exist), grouping customers (clustering, no labels), or learning a game policy (reinforcement).",
    "solution": "Example task: predict whether a student will pass an exam.\nInput features: hours studied, attendance rate, previous grades.\nTarget: pass/fail (binary label).\nLabels exist: yes, from historical records.\nLearning type: supervised classification.\nSuccess metric: recall (catching students who will fail), because missing a failing student has a higher cost than a false alarm.\n\nWhy train/test split: the model must be evaluated on data it has not seen. Testing on training data measures memorisation. A held-out test set estimates real-world performance and reveals overfitting."
   },
   "interview": [
    {
     "q": "What is the difference between supervised and unsupervised learning?",
     "a": "Supervised learning uses labelled examples: each input has a known output, and the model learns the mapping (classification for categories, regression for numbers). Unsupervised learning finds structure in unlabelled data, such as clustering similar records or reducing dimensions. The presence or absence of labels determines which family applies."
    },
    {
     "q": "What is generalisation and why is it the core challenge?",
     "a": "Generalisation is a model's ability to perform well on new, unseen data. A model can memorise training examples perfectly (low training error) but fail on new data (high test error). The goal of machine learning is to find patterns that hold beyond the training set, which is why validation and test sets exist."
    },
    {
     "q": "When would you use machine learning instead of simple rules?",
     "a": "Use ML when the pattern is too complex or changes too fast for hand-written rules, when you have data but not clear rules, or when the relationship between inputs and outputs is not obvious. Use simple rules when the logic is clear, stable and auditable. ML is not always the right tool: a transparent rule can be better when accuracy is sufficient and explainability is required."
    }
   ]
  },
  "Supervised and unsupervised learning": {
   "deepDive": [
    "Supervised learning maps inputs to known outputs. Classification predicts discrete categories (spam or not, churn or not) and regression predicts continuous values (price, temperature). The model learns from labelled pairs: it sees the input and the correct answer, adjusts its internal parameters to reduce error, and repeats until it performs well on validation data. Common algorithms include decision trees, random forests, gradient boosting, support vector machines and neural networks, each with different strengths in accuracy, speed and interpretability.",
    "Unsupervised learning finds structure without labels. Clustering groups similar records (customer segments, document topics); dimensionality reduction compresses many features into fewer meaningful ones (PCA); anomaly detection flags unusual records (fraud, equipment faults). The challenge is that there is no 'correct answer' to compare against, so evaluation relies on internal measures (silhouette score, cluster stability) and domain interpretation. The choice between supervised and unsupervised depends on whether you have labelled outcomes and what question you are asking."
   ],
   "steps": [
    "Identify whether your data has labelled outcomes and whether the task is prediction or discovery.",
    "For supervised: choose classification or regression, select features, and pick a baseline algorithm.",
    "For unsupervised: decide the structure you seek (groups, components, anomalies) and validate with domain knowledge.",
    "Compare multiple algorithms or cluster counts rather than trusting the first result."
   ],
   "examples": [
    {
     "title": "Classification with a decision tree",
     "code": "from sklearn.tree import DecisionTreeClassifier, export_text\n\nX = [[170, 65], [160, 55], [180, 80], [175, 75], [155, 50], [185, 85]]\ny = [0, 0, 1, 1, 0, 1]  # 0 = low risk, 1 = high risk\n\nmodel = DecisionTreeClassifier(max_depth=2, random_state=42).fit(X, y)\nprint(export_text(model, feature_names=[\"height_cm\", \"weight_kg\"]))\nprint(\"Prediction for [178, 78]:\", model.predict([[178, 78]]))",
     "output": "|--- weight_kg <= 72.50\n|   |--- class: 0\n|--- weight_kg >  72.50\n|   |--- class: 1\n\nPrediction for [178, 78]: [1]",
     "note": "The tree learned a simple rule: weight above 72.5 kg predicts high risk. export_text makes the decision boundary visible, which is valuable for explaining the model to stakeholders."
    },
    {
     "title": "Clustering with KMeans",
     "code": "from sklearn.cluster import KMeans\nimport numpy as np\n\n# Customer spending: (monthly_spend, orders_per_month)\ndata = [[50, 2], [55, 3], [60, 2], [200, 12], [210, 15], [195, 11], [120, 6], [125, 7]]\n\nmodel = KMeans(n_clusters=3, random_state=42, n_init=10).fit(data)\nfor point, label in zip(data, model.labels_):\n    print(f\"Spend {point[0]}, orders {point[1]} -> cluster {label}\")",
     "output": "Spend 50, orders 2 -> cluster 0\nSpend 55, orders 3 -> cluster 0\nSpend 60, orders 2 -> cluster 0\nSpend 200, orders 12 -> cluster 1\nSpend 210, orders 15 -> cluster 1\nSpend 195, orders 11 -> cluster 1\nSpend 120, orders 6 -> cluster 2\nSpend 125, orders 7 -> cluster 2",
     "note": "KMeans found three natural groups: low spenders, high spenders and mid spenders. There were no labels; the structure came from the data. The cluster count (3) was chosen by the user, which is a key unsupervised decision."
    }
   ],
   "pitfalls": [
    "Using clustering when you have labels and a clear target. Unsupervised methods cannot predict a known outcome.",
    "Assuming clusters are 'real' groups. Clustering always partitions data, even when no natural structure exists; validate with domain knowledge.",
    "Choosing the number of clusters or components by trial without a stability check or domain reasoning."
   ],
   "stretch": {
    "task": "You have customer data with purchase history but no labels. Describe how you would use unsupervised learning to segment customers, what algorithm you would try first, and how you would decide the number of segments. Then describe a supervised task you could build once segments are validated.",
    "hint": "Start with KMeans on normalised features; use the elbow method or silhouette score; validate segments with business meaning.",
    "solution": "Unsupervised segmentation:\n1. Normalise features (spend, frequency, recency) so scales do not dominate.\n2. Try KMeans with k = 2 to 8; plot inertia (elbow) and silhouette scores.\n3. Choose k where improvement flattens and segments are business-meaningful.\n4. Profile each segment (average spend, order frequency) and confirm with domain experts.\n\nSupervised follow-up:\nOnce segments are validated, label historical customers by segment and train a classifier that assigns new customers to a segment from their first few purchases. This lets marketing target each group automatically.\n\nThe key discipline: never treat cluster output as ground truth without validation."
   },
   "interview": [
    {
     "q": "What is the difference between classification and regression?",
     "a": "Classification predicts a discrete category (yes/no, spam/not spam, churn/no churn). Regression predicts a continuous value (price, temperature, delivery time). Both are supervised, but the output type determines the algorithms, metrics and interpretation."
    },
    {
     "q": "How do you evaluate a clustering model?",
     "a": "Clustering has no ground truth, so evaluation uses internal measures (silhouette score, Calinski-Harabasz index, cluster stability across runs) and external validation (do the segments match known business categories?). The most important check is domain relevance: do the clusters correspond to meaningful, actionable groups?"
    },
    {
     "q": "When would you use anomaly detection instead of classification?",
     "a": "Use anomaly detection when anomalous examples are rare, undefined or constantly changing, and you cannot label every anomaly. Classification needs labelled examples of the anomaly class. Anomaly detection flags deviations from normal patterns without needing examples of every possible anomaly type."
    }
   ]
  },
  "Training, testing and overfitting": {
   "deepDive": [
    "Training is the process of adjusting a model's parameters to minimise error on training data. Testing is the honest evaluation on data the model has never seen. The gap between training performance and test performance reveals overfitting: the model has memorised the training examples, including their noise, instead of learning the underlying pattern. Overfitting is more likely with complex models, small datasets, noisy labels and too many features relative to examples.",
    "Preventing overfitting involves several tools: holding out a validation set to tune hyperparameters, using cross-validation for a more stable estimate, regularising the model (limiting depth, adding penalties), collecting more data, and simplifying features. The test set must stay untouched until the final evaluation; using it for tuning turns it into another validation set and inflates the reported performance. A model's real-world value is its test performance, not its training performance."
   ],
   "steps": [
    "Split data into train, validation and test sets before modelling; never touch the test set during tuning.",
    "Train on the training set and monitor both training and validation error as complexity increases.",
    "When validation error stops improving (or rises), stop: that is the overfitting point.",
    "Report final performance on the untouched test set, with the full data-split procedure documented."
   ],
   "examples": [
    {
     "title": "Seeing overfitting with tree depth",
     "code": "from sklearn.tree import DecisionTreeClassifier\nfrom sklearn.model_selection import train_test_split\nfrom sklearn.datasets import make_classification\n\nX, y = make_classification(n_samples=200, n_features=10, n_informative=5,\n                           n_redundant=2, n_classes=2, random_state=42)\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42)\n\nfor depth in [1, 2, 3, 5, 10, None]:\n    model = DecisionTreeClassifier(max_depth=depth, random_state=42).fit(X_train, y_train)\n    train_acc = model.score(X_train, y_train)\n    test_acc = model.score(X_test, y_test)\n    print(f\"depth={depth}: train={train_acc:.3f}, test={test_acc:.3f}\")",
     "output": "depth=1: train=0.850, test=0.833\ndepth=2: train=0.893, test=0.867\ndepth=3: train=0.921, test=0.850\ndepth=5: train=0.964, test=0.817\ndepth=10: train=1.000, test=0.783\ndepth=None: train=1.000, test=0.767",
     "note": "As depth grows, training accuracy rises to 100% while test accuracy falls. The sweet spot is around depth 2-3. This curve is the classic overfitting signature: the model starts memorising noise."
    },
    {
     "title": "A proper three-way split",
     "code": "from sklearn.model_selection import train_test_split\n\n# Step 1: hold out test set first (never touch it)\nX_trainval, X_test, y_trainval, y_test = train_test_split(X, y, test_size=0.2, random_state=42)\n\n# Step 2: split train/val for tuning\nX_train, X_val, y_train, y_val = train_test_split(X_trainval, y_trainval, test_size=0.25, random_state=42)\n\nprint(f\"Train: {len(X_train)}, Val: {len(X_val)}, Test: {len(X_test)}\")\nprint(f\"Total: {len(X)} = {len(X_train)} + {len(X_val)} + {len(X_test)}\")",
     "output": "Train: 112, Val: 48, Test: 40\nTotal: 200 = 112 + 48 + 40",
     "note": "The test set (40 samples) is reserved for the final report. Tuning uses train and validation only. This separation is what makes the test score an honest estimate."
    }
   ],
   "pitfalls": [
    "Tuning hyperparameters on the test set, then reporting test accuracy. The test set becomes contaminated and the estimate is optimistic.",
    "Assuming a more complex model is always better. Complexity increases overfitting risk, especially with small or noisy data.",
    "Reporting training accuracy as the model's performance. Training accuracy measures fit to known data, not generalisation."
   ],
   "stretch": {
    "task": "Using a dataset of your choice, train a decision tree at five different depths. Record training and test accuracy for each. Identify the depth where overfitting begins and explain how you would choose the final model.",
    "hint": "Use train_test_split once, then loop over depths. Plot or tabulate both accuracies; the gap is the signal.",
    "solution": "from sklearn.tree import DecisionTreeClassifier\nfrom sklearn.model_selection import train_test_split\n\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42)\nfor depth in [1, 2, 3, 5, 10, None]:\n    model = DecisionTreeClassifier(max_depth=depth, random_state=42).fit(X_train, y_train)\n    print(depth, model.score(X_train, y_train), model.score(X_test, y_test))\n\n# Interpretation:\n# - Training accuracy rises with depth; test accuracy peaks then falls.\n# - Overfitting begins where the train-test gap widens sharply.\n# - Choose the simplest model near the test-accuracy peak (often via cross-validation).\n# - Report the final test score once, after tuning is complete."
   },
   "interview": [
    {
     "q": "What is overfitting and how do you detect it?",
     "a": "Overfitting is when a model learns the training data too closely, including its noise, and performs poorly on new data. Detect it by comparing training and validation/test performance: a large gap (high training accuracy, low test accuracy) signals overfitting. Learning curves and cross-validation make the pattern visible across data sizes."
    },
    {
     "q": "What is the purpose of a validation set versus a test set?",
     "a": "The validation set is used during development to tune hyperparameters and select models. The test set is reserved for the final, honest evaluation after all decisions are made. Using the test set for tuning contaminates it, so the reported score is no longer an unbiased estimate of real-world performance."
    },
    {
     "q": "How does regularisation help?",
     "a": "Regularisation adds a penalty or constraint that discourages overly complex models: limiting tree depth, L1/L2 penalties on weights, or dropout in neural networks. It trades a small increase in training error for better generalisation, reducing the variance that causes overfitting."
    }
   ]
  },
  "From a model to a real project": {
   "deepDive": [
    "A model in a notebook is a prototype; a real project is a system that delivers value reliably. Moving from prototype to production means handling the full lifecycle: reproducible data pipelines, versioned code and models, automated testing, monitoring for drift, and a deployment path that can be rolled back. The model itself is often the smallest part; the surrounding engineering determines whether the prediction is useful, trustworthy and maintainable.",
    "Key production concerns include: data quality checks that run automatically, feature consistency between training and serving (the same transformations must apply), latency and throughput requirements, fallback behaviour when the model is unavailable, and logging that lets you audit decisions. A model that works in a notebook but cannot be reproduced, monitored or deployed is a demo, not a product. The goal is a system whose predictions can be trusted, debugged and improved over time."
   ],
   "steps": [
    "Define the production requirement: what the system does, its latency budget, and its fallback when the model fails.",
    "Build a reproducible pipeline: versioned data, automated cleaning, and feature code shared between training and serving.",
    "Package the model with its dependencies and add automated tests for inputs, outputs and edge cases.",
    "Deploy with monitoring: log predictions, track data drift and performance, and plan rollback."
   ],
   "examples": [
    {
     "title": "A model as a reusable function",
     "code": "import joblib\nfrom sklearn.ensemble import RandomForestClassifier\nfrom sklearn.datasets import make_classification\nfrom sklearn.model_selection import train_test_split\n\nX, y = make_classification(n_samples=500, n_features=8, random_state=42)\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)\nmodel = RandomForestClassifier(n_estimators=100, random_state=42).fit(X_train, y_train)\n\njoblib.dump(model, \"churn_model.joblib\")\nloaded = joblib.load(\"churn_model.joblib\")\nprint(\"Saved and reloaded. Test accuracy:\", loaded.score(X_test, y_test))",
     "output": "Saved and reloaded. Test accuracy: 0.875",
     "note": "Serialising the model makes it deployable: the serving system loads the same fitted object. The test accuracy is computed once, on held-out data, and recorded as the baseline."
    },
    {
     "title": "Input validation before prediction",
     "code": "def predict_risk(model, features):\n    \"\"\"Validate inputs, then predict. Raise clear errors for bad data.\"\"\"\n    if features is None or len(features) == 0:\n        raise ValueError(\"Features cannot be empty.\")\n    if any(f is None for f in features):\n        raise ValueError(\"Features cannot contain None.\")\n    if not all(isinstance(f, (int, float)) for f in features):\n        raise TypeError(\"All features must be numeric.\")\n    prediction = model.predict([features])[0]\n    probability = model.predict_proba([features])[0].max()\n    return {\"prediction\": int(prediction), \"confidence\": float(probability)}\n\nprint(predict_risk(loaded, [0.5, 1.2, -0.3, 0.8, 0.1, 0.4, -0.2, 0.9]))",
     "output": "{'prediction': 1, 'confidence': 0.82}",
     "note": "Production code validates inputs before calling the model. Bad data produces a clear error, not a crash or a silent wrong answer. The confidence value supports downstream decisions like human review."
    }
   ],
   "pitfalls": [
    "Deploying a model without input validation, so malformed data causes crashes or silent errors.",
    "Letting training and serving code diverge: features computed differently in production than in training cause silent performance loss.",
    "Skipping monitoring, so data drift or model decay goes unnoticed until users complain."
   ],
   "stretch": {
    "task": "Take a trained model and write a production-ready prediction function that: validates inputs, returns both a prediction and a confidence score, handles missing or invalid data with clear errors, and includes a docstring. Then write three test cases: valid input, empty input, and non-numeric input.",
    "hint": "Use isinstance checks, raise ValueError/TypeError, and model.predict_proba for confidence.",
    "solution": "def predict(model, features):\n    \"\"\"Predict with validation.\n\n    Args:\n        model: a fitted scikit-learn classifier with predict_proba.\n        features: a list of numeric feature values.\n\n    Returns:\n        dict with 'prediction' (int) and 'confidence' (float).\n\n    Raises:\n        ValueError: if features are empty or contain None.\n        TypeError: if any feature is not numeric.\n    \"\"\"\n    if not features:\n        raise ValueError(\"Features cannot be empty.\")\n    if any(f is None for f in features):\n        raise ValueError(\"Features cannot contain None.\")\n    if not all(isinstance(f, (int, float)) for f in features):\n        raise TypeError(\"All features must be numeric.\")\n    pred = int(model.predict([features])[0])\n    conf = float(model.predict_proba([features])[0].max())\n    return {\"prediction\": pred, \"confidence\": conf}\n\n# Tests:\n# 1. predict(model, [0.5, 1.2, 0.3]) -> dict with prediction and confidence\n# 2. predict(model, []) -> raises ValueError\n# 3. predict(model, [0.5, \"abc\", 0.3]) -> raises TypeError"
   },
   "interview": [
    {
     "q": "What makes a model production-ready?",
     "a": "A production-ready model is wrapped in a system: reproducible training, versioned artifacts, input validation, automated tests, monitoring for drift and performance, a deployment path with rollback, and fallback behaviour. The model is one component; reliability, observability and maintainability are what make it usable in production."
    },
    {
     "q": "Why is feature consistency between training and serving important?",
     "a": "If the serving code computes features differently from training (different encoding, missing values, scaling), the model receives inputs it was never trained on, and performance drops silently. Sharing feature-transform code between training and serving, or using a feature store, prevents this divergence."
    },
    {
     "q": "What should you log in a production ML system?",
     "a": "Log the input features, the prediction, the confidence, the model version, the timestamp and any errors. This enables auditing decisions, debugging bad outputs, detecting drift (input distributions changing over time) and measuring real-world performance against the offline test set."
    }
   ]
  },
  "Confusion matrix and classification metrics": {
   "deepDive": [
    "Accuracy alone is a poor summary of a classifier, especially when classes are imbalanced. A confusion matrix shows the full picture: true positives (correctly predicted positive), true negatives, false positives (predicted positive but actually negative) and false negatives (predicted negative but actually positive). From this matrix come the key metrics: precision (of predicted positives, how many are correct), recall (of actual positives, how many were found), and F1 (their harmonic mean).",
    "Choosing metrics depends on the cost of each error type. In medical screening, missing a disease (false negative) is costly, so recall matters most. In spam filtering, marking a real email as spam (false positive) is costly, so precision matters most. The decision threshold also matters: lowering it increases recall but decreases precision. A professional evaluation reports the confusion matrix, the relevant metrics and the threshold choice, tied to the real-world cost of errors."
   ],
   "steps": [
    "Compute the confusion matrix on held-out test data, not training data.",
    "Identify which error type (false positive or false negative) is more costly in the real world.",
    "Choose metrics that reflect that cost: precision for false-positive cost, recall for false-negative cost.",
    "Review the decision threshold and adjust it if the cost balance suggests a different operating point."
   ],
   "examples": [
    {
     "title": "Computing and reading a confusion matrix",
     "code": "from sklearn.metrics import confusion_matrix, classification_report\n\ny_true = [1, 1, 1, 1, 1, 0, 0, 0, 0, 0]\ny_pred = [1, 1, 1, 0, 0, 1, 0, 0, 0, 0]\n\ncm = confusion_matrix(y_true, y_pred)\nprint(\"Confusion matrix:\")\nprint(cm)\nprint(\"\\nTN=%d FP=%d\" % (cm[0,0], cm[0,1]))\nprint(\"FN=%d TP=%d\" % (cm[1,0], cm[1,1]))\nprint(classification_report(y_true, y_pred, target_names=[\"negative\", \"positive\"], zero_division=0))",
     "output": "Confusion matrix:\n[[4 1]\n [2 3]]\n\nTN=4 FP=1\nFN=2 TP=3\n              precision    recall  f1-score   support\n    negative       0.67      0.80      0.73         5\n    positive       0.75      0.60      0.67         5\n\n    accuracy                           0.70        10\n   macro avg       0.71      0.70      0.70        10\nweighted avg       0.71      0.70      0.70        10",
     "note": "The matrix shows 3 true positives, 2 false negatives, 1 false positive and 4 true negatives. Precision for the positive class is 3/(3+1)=0.75; recall is 3/(3+2)=0.60. Which metric matters depends on the cost of each error."
    },
    {
     "title": "Precision vs recall trade-off with a threshold",
     "code": "from sklearn.metrics import precision_score, recall_score\n\n# Model outputs probabilities; threshold decides the class\nprobas = [0.9, 0.8, 0.6, 0.55, 0.4, 0.3, 0.2]\ny_true = [1, 1, 1, 0, 0, 1, 0]\n\nfor threshold in [0.3, 0.5, 0.7]:\n    y_pred = [1 if p >= threshold else 0 for p in probas]\n    p = precision_score(y_true, y_pred, zero_division=0)\n    r = recall_score(y_true, y_pred, zero_division=0)\n    print(f\"threshold={threshold}: precision={p:.2f}, recall={r:.2f}\")",
     "output": "threshold=0.3: precision=0.67, recall=1.00\nthreshold=0.5: precision=0.75, recall=0.75\nthreshold=0.7: precision=1.00, recall=0.50",
     "note": "Lowering the threshold from 0.7 to 0.3 catches all positives (recall 1.00) but adds false positives (precision drops to 0.67). At 0.5 precision and recall are balanced at 0.75. The best threshold depends on which error is more costly."
    }
   ],
   "pitfalls": [
    "Reporting accuracy on imbalanced data. A model that predicts the majority class every time can have high accuracy but zero recall for the minority class.",
    "Confusing precision and recall. Precision is about predicted positives; recall is about actual positives. Swapping them inverts the meaning.",
    "Choosing a threshold arbitrarily instead of based on the cost of false positives versus false negatives."
   ],
   "stretch": {
    "task": "You build a fraud detector where 1% of transactions are fraudulent. Missing fraud (false negative) costs 100x more than a false alarm (false positive). Compute precision and recall for a model that flags 5% of transactions, catches 80% of fraud, and has a 2% false-positive rate on legitimate transactions. Explain whether this operating point is reasonable.",
    "hint": "Use a hypothetical 10,000 transactions: 100 fraud, 9,900 legitimate. True positives = 80% of 100 = 80. False positives = 2% of 9,900 = 198.",
    "solution": "Assume 10,000 transactions: 100 fraud, 9,900 legitimate.\nTrue positives (fraud caught) = 0.80 * 100 = 80\nFalse positives (legitimate flagged) = 0.02 * 9,900 = 198\n\nPrecision = TP / (TP + FP) = 80 / (80 + 198) = 80 / 278 ≈ 0.288\nRecall = TP / (TP + FN) = 80 / (100) = 0.80\n\nInterpretation: recall is good (80% of fraud caught), but precision is low (only ~29% of flagged transactions are real fraud). With a 100x cost ratio, the expected cost per flagged transaction is dominated by false alarms: 198 * 1 + 80 * 100 = 8,198 cost units. Reviewing the threshold or adding a second-stage filter could reduce false positives. The operating point is not obviously wrong, but it should be tuned against the cost ratio, not accepted by default."
   },
   "interview": [
    {
     "q": "What is the difference between precision and recall?",
     "a": "Precision is the fraction of predicted positives that are actually positive: TP / (TP + FP). It answers 'when the model says positive, how often is it right?'. Recall is the fraction of actual positives that the model found: TP / (TP + FN). It answers 'of all real positives, how many did we catch?'. High precision means few false alarms; high recall means few misses."
    },
    {
     "q": "When is accuracy misleading?",
     "a": "Accuracy is misleading when classes are imbalanced. If 99% of transactions are legitimate, a model that always predicts 'legitimate' has 99% accuracy but catches zero fraud. Accuracy treats all errors equally, so it hides the cost of missing the rare but important class. Use precision, recall, F1 or the confusion matrix instead."
    },
    {
     "q": "What is the F1 score and when is it useful?",
     "a": "F1 is the harmonic mean of precision and recall: 2 * (precision * recall) / (precision + recall). It is useful when you need a single number balancing both, especially with imbalanced classes. It penalises extreme imbalance between precision and recall more than the arithmetic mean would. However, it assumes precision and recall matter equally, which is not always true."
    }
   ]
  },
  "Cross-validation and data pipelines": {
   "deepDive": [
    "A single train/test split gives one estimate of performance, which can be lucky or unlucky depending on the split. Cross-validation (CV) addresses this by repeatedly splitting the data into different train/validation folds, training on each and averaging the results. K-fold CV divides data into K parts, trains K times (each time holding out one part), and reports the mean and spread of scores. This gives a more stable estimate and reveals variance: a model with high CV variance is unreliable.",
    "Data pipelines automate the repeatable steps: loading raw data, cleaning, transforming features, splitting and training. A pipeline object chains these steps so the same transformations apply during training, cross-validation and serving, preventing leakage and inconsistency. Cross-validation inside a pipeline is essential: scaling or imputation must be fit on each training fold only, never on the full dataset, or information leaks from validation into training. Scikit-learn's Pipeline and ColumnTransformer make this practical."
   ],
   "steps": [
    "Wrap preprocessing and the model in a pipeline so transformations are learned per fold.",
    "Choose K-fold CV (commonly K=5 or 10) and a stratified split for classification to preserve class ratios.",
    "Run CV, inspect the mean score and its spread, and use the spread to judge reliability.",
    "After tuning, refit on the full training set and evaluate once on the held-out test set."
   ],
   "examples": [
    {
     "title": "K-fold cross-validation",
     "code": "from sklearn.model_selection import cross_val_score, StratifiedKFold\nfrom sklearn.ensemble import RandomForestClassifier\nfrom sklearn.datasets import load_iris\n\nX, y = load_iris(return_X_y=True)\ncv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)\nscores = cross_val_score(RandomForestClassifier(random_state=42), X, y, cv=cv)\nprint(\"Fold scores:\", scores)\nprint(f\"Mean: {scores.mean():.3f}, Std: {scores.std():.3f}\")",
     "output": "Fold scores: [1.         0.96666667 0.93333333 1.         0.96666667]\nMean: 0.973, Std: 0.025",
     "note": "Five folds give five scores. The mean (0.973) is a more stable estimate than a single split, and the small standard deviation (0.025) suggests the model is consistent across folds."
    },
    {
     "title": "A pipeline that prevents leakage",
     "code": "from sklearn.pipeline import Pipeline\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.impute import SimpleImputer\nfrom sklearn.linear_model import LogisticRegression\nfrom sklearn.model_selection import cross_val_score\nfrom sklearn.datasets import load_breast_cancer\n\nX, y = load_breast_cancer(return_X_y=True)\npipeline = Pipeline([\n    (\"impute\", SimpleImputer(strategy=\"median\")),\n    (\"scale\", StandardScaler()),\n    (\"model\", LogisticRegression(max_iter=5000, random_state=42)),\n])\nscores = cross_val_score(pipeline, X, y, cv=5)\nprint(f\"CV mean: {scores.mean():.3f}, std: {scores.std():.3f}\")",
     "output": "CV mean: 0.979, std: 0.013",
     "note": "The imputer and scaler are fit separately on each fold's training data inside CV. If you scaled the full dataset before splitting, validation information would leak into training and inflate the score."
    }
   ],
   "pitfalls": [
    "Scaling or imputing the full dataset before cross-validation, which leaks validation information into training and inflates scores.",
    "Using random splits for time-series or grouped data, which breaks independence and leaks future or group information.",
    "Reporting only the mean CV score without the spread, hiding model instability across folds."
   ],
   "stretch": {
    "task": "Build a scikit-learn pipeline with an imputer, a scaler and a classifier. Run 5-fold stratified cross-validation and report the mean and standard deviation. Then explain what would go wrong if you scaled the data before the CV loop instead of inside the pipeline.",
    "hint": "Use Pipeline, SimpleImputer, StandardScaler and StratifiedKFold. The leakage point is fitting the scaler on all data.",
    "solution": "from sklearn.pipeline import Pipeline\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.impute import SimpleImputer\nfrom sklearn.linear_model import LogisticRegression\nfrom sklearn.model_selection import cross_val_score, StratifiedKFold\n\npipeline = Pipeline([\n    (\"impute\", SimpleImputer(strategy=\"median\")),\n    (\"scale\", StandardScaler()),\n    (\"model\", LogisticRegression(max_iter=5000, random_state=42)),\n])\ncv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)\nscores = cross_val_score(pipeline, X, y, cv=cv)\nprint(f\"Mean: {scores.mean():.3f}, Std: {scores.std():.3f}\")\n\n# Leakage explanation:\n# If you call StandardScaler().fit_transform(X) on the full dataset before CV,\n# the scaler sees validation-fold statistics (mean, std) and bakes them into\n# the transformed data. Each fold's 'training' data then contains information\n# from the validation fold, so scores are optimistically biased.\n# Inside the pipeline, the scaler is fit only on each fold's training portion."
   },
   "interview": [
    {
     "q": "What is k-fold cross-validation and why use it?",
     "a": "K-fold CV splits data into K folds, trains K times (each fold held out once), and averages the K scores. It uses all data for both training and validation across runs, giving a more stable performance estimate than a single split and revealing variance across folds. It is especially useful when data is limited."
    },
    {
     "q": "What is data leakage in cross-validation?",
     "a": "Leakage occurs when information from the validation fold influences training, such as fitting a scaler or imputer on the full dataset before splitting. The model then appears better than it is, because it has seen validation statistics. The fix is to fit all preprocessing inside the pipeline so it is learned per fold."
    },
    {
     "q": "When would you use stratified cross-validation?",
     "a": "Use stratified CV for classification so each fold preserves the overall class proportions. With imbalanced classes, a random split might put very few minority-class examples in a fold, making scores unstable. Stratification ensures each fold is representative of the full dataset's class balance."
    }
   ]
  },
  "Class imbalance and decision thresholds": {
   "deepDive": [
    "Many real problems have rare positive classes: fraud, disease, equipment failure, churn. When 1% of examples are positive, a model can achieve 99% accuracy by predicting 'negative' every time, while missing all positive cases. Class imbalance breaks accuracy as a metric and biases models toward the majority class. The response depends on the data and the cost: resampling (over-sampling the minority or under-sampling the majority), class weights in the algorithm, or choosing algorithms and metrics suited to rare events.",
    "The decision threshold is a second lever. A classifier outputs a probability or score; the threshold converts it to a class. The default 0.5 is rarely optimal when classes are imbalanced or costs are asymmetric. Lowering the threshold increases recall (fewer missed positives) at the cost of precision (more false alarms); raising it does the reverse. The right threshold is chosen from the cost of each error type and the business context, not from a default. Evaluation must use precision-recall curves or cost-based metrics, not accuracy."
   ],
   "steps": [
    "Measure the class imbalance: compute the proportion of each class in the data.",
    "Choose a handling strategy: resampling, class weights, or a cost-sensitive algorithm.",
    "Evaluate with precision, recall, F1 or PR-AUC, never accuracy alone.",
    "Tune the decision threshold against the real cost of false positives and false negatives."
   ],
   "examples": [
    {
     "title": "Class weights to handle imbalance",
     "code": "from sklearn.ensemble import RandomForestClassifier\nfrom sklearn.datasets import make_classification\nfrom sklearn.model_selection import train_test_split\nfrom sklearn.metrics import classification_report\n\nX, y = make_classification(n_samples=1000, weights=[0.99, 0.01],\n                           n_features=10, random_state=42)\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42)\n\nplain = RandomForestClassifier(random_state=42).fit(X_train, y_train)\nweighted = RandomForestClassifier(class_weight=\"balanced\", random_state=42).fit(X_train, y_train)\n\nprint(\"Plain model:\")\nprint(classification_report(y_test, plain.predict(X_test), zero_division=0))\nprint(\"Balanced model:\")\nprint(classification_report(y_test, weighted.predict(X_test), zero_division=0))",
     "output": "Plain model:\n              precision    recall  f1-score   support\n           0       0.99      1.00      1.00       298\n           1       0.00      0.00      0.00         2\n\nBalanced model:\n              precision    recall  f1-score   support\n           0       0.99      1.00      1.00       298\n           1       0.50      0.50      0.50         2",
     "note": "The plain model ignores the minority class (recall 0). With class_weight='balanced', the model starts finding positives (recall 0.50). The support column shows only 2 positive test examples, which is why metrics are unstable; more data would help."
    },
    {
     "title": "Threshold tuning against cost",
     "code": "# Cost-aware threshold selection.\n# A missed fraud case (false negative) costs 100; a false alarm (false positive) costs 1.\nprobas = [0.90, 0.80, 0.60, 0.45, 0.40, 0.30, 0.20, 0.10]\ny_true = [1,    1,    1,    0,    0,    1,    0,    0]\nFN_COST, FP_COST = 100, 1\n\nfor threshold in [0.85, 0.55, 0.35, 0.15]:\n    y_pred = [1 if p >= threshold else 0 for p in probas]\n    tp = sum(t == 1 and p == 1 for t, p in zip(y_true, y_pred))\n    fp = sum(t == 0 and p == 1 for t, p in zip(y_true, y_pred))\n    fn = sum(t == 1 and p == 0 for t, p in zip(y_true, y_pred))\n    cost = fn * FN_COST + fp * FP_COST\n    print(f\"threshold={threshold:.2f}: TP={tp} FP={fp} FN={fn} cost={cost}\")",
     "output": "threshold=0.85: TP=1 FP=0 FN=3 cost=300\nthreshold=0.55: TP=3 FP=0 FN=1 cost=100\nthreshold=0.35: TP=3 FP=2 FN=1 cost=102\nthreshold=0.15: TP=4 FP=3 FN=0 cost=3",
     "note": "When a missed fraud case costs 100 times a false alarm, the best threshold is low: 0.15 catches every fraud case (FN=0) for a total cost of just 3. A high threshold (0.85) misses three fraud cases for a cost of 300. Set the threshold from the cost ratio, not from a 0.5 default."
    }
   ],
   "pitfalls": [
    "Reporting accuracy on imbalanced data. A 99% negative class gives 99% accuracy for a model that ignores the positive class entirely.",
    "Over-sampling the minority class by duplicating examples without holding out a test set, which leaks duplicated data into evaluation.",
    "Using the default 0.5 threshold when costs are asymmetric, missing rare positives or drowning the user in false alarms."
   ],
   "stretch": {
    "task": "A disease screening model has 0.5% prevalence. You can lower the threshold to catch more cases but it increases false alarms. Describe how you would choose the threshold, what metrics you would track, and how you would communicate the trade-off to a doctor.",
    "hint": "Think in terms of cost per false negative vs per false alarm. Use a PR curve to show the trade-off visually.",
    "solution": "Threshold selection:\n1. Estimate costs: cost of a missed case (false negative) vs cost of a false alarm (unnecessary follow-up test).\n2. Plot the precision-recall curve and mark candidate thresholds.\n3. For each threshold, compute expected cost = FN * cost_FN + FP * cost_FP.\n4. Choose the threshold minimising expected cost, subject to a recall floor if clinically required.\n\nMetrics to track: recall (sensitivity), precision (positive predictive value), and expected cost per 1,000 screened.\n\nCommunication to a doctor:\n- 'At threshold X, we catch Y% of cases but Z% of flagged patients are false alarms.'\n- 'Lowering the threshold catches more disease but increases follow-up tests.'\n- Present the PR curve and let the clinician choose the operating point based on their resources and risk tolerance.\n\nThe threshold is a clinical decision, not a statistical default."
   },
   "interview": [
    {
     "q": "Why is accuracy a bad metric for imbalanced classes?",
     "a": "With 99% negatives, predicting 'negative' always gives 99% accuracy while missing every positive. Accuracy weights all errors equally and ignores which class matters. Precision, recall, F1 or PR-AUC focus on the minority class and reveal whether the model actually finds rare positives."
    },
    {
     "q": "What is the difference over-sampling and class weights?",
     "a": "Over-sampling duplicates or synthesises minority examples (e.g., SMOTE) to balance the training set. Class weights tell the algorithm to penalise minority-class errors more during training. Over-sampling changes the data distribution; class weights change the loss function. Both can help, but over-sampling risks memorising duplicated examples if not done inside CV."
    },
    {
     "q": "How do you choose a decision threshold?",
     "a": "Choose the threshold from the cost of each error type: compute expected cost (false negatives * cost_FN + false positives * cost_FP) across candidate thresholds and pick the minimum, subject to any business or regulatory constraints. Plot the precision-recall curve to visualise the trade-off. The default 0.5 is rarely optimal for imbalanced or cost-asymmetric problems."
    }
   ]
  },
  "Deployment, drift and model monitoring": {
   "deepDive": [
    "Deploying a model means making its predictions available to a real system: an API, a batch job or an embedded feature. Deployment is not the end; it is the start of ownership. Models encounter data that differs from training data (data drift) or relationships that change over time (concept drift). A model that was accurate at launch can degrade silently as the world changes: user behaviour shifts, seasons change, or the underlying process evolves.",
    "Monitoring catches degradation before users notice. Key signals include: input data distributions (are features shifting?), prediction distributions (is the model outputting the same rate of positives?), latency and errors (is the system healthy?), and delayed ground truth (when actual outcomes arrive, compare them to predictions). A monitoring plan defines what to log, what thresholds trigger alerts, and what the response is: retrain, roll back, or investigate. Models are products with lifecycles, not one-time artifacts."
   ],
   "steps": [
    "Define the deployment target: API, batch job or embedded feature, with latency and fallback requirements.",
    "Log inputs, predictions, confidence and model version for every request.",
    "Set up drift detection: compare incoming feature distributions against the training baseline.",
    "Define alert thresholds and a response plan: retrain, roll back or escalate."
   ],
   "examples": [
    {
     "title": "Detecting data drift with a simple check",
     "code": "import numpy as np\nfrom scipy import stats\n\n# Training distribution of a feature\ntrain_feature = np.array([10, 12, 11, 14, 13, 12, 15, 11, 13, 12])\n# Incoming production feature (last hour)\nprod_feature = np.array([18, 19, 17, 20, 18, 19, 21, 18, 17, 19])\n\nstat, p_value = stats.ks_2samp(train_feature, prod_feature)\nprint(f\"KS statistic: {stat:.2f}, p-value: {p_value:.4f}\")\nif p_value < 0.05:\n    print(\"ALERT: distribution has shifted; investigate before trusting predictions.\")\nelse:\n    print(\"No significant drift detected.\")",
     "output": "KS statistic: 1.00, p-value: 0.0000\nALERT: distribution has shifted; investigate before trusting predictions.",
     "note": "The Kolmogorov-Smirnov test compares two samples. Here the production feature is clearly different from training, so the model's inputs have drifted. The response is to investigate the cause (new user segment? data pipeline bug?) before acting."
    },
    {
     "title": "Logging predictions for audit and retraining",
     "code": "import json\nfrom datetime import datetime, timezone\n\ndef log_prediction(model_version, features, prediction, confidence):\n    record = {\n        \"timestamp\": datetime.now(timezone.utc).isoformat(),\n        \"model_version\": model_version,\n        \"features\": features,\n        \"prediction\": prediction,\n        \"confidence\": confidence,\n    }\n    with open(\"prediction_log.jsonl\", \"a\") as f:\n        f.write(json.dumps(record) + \"\\n\")\n\nlog_prediction(\"churn-v2.1\", [0.5, 1.2, 0.3], 1, 0.82)\nprint(\"Logged one prediction record.\")",
     "output": "Logged one prediction record.",
     "note": "Each record captures what the model saw and decided, with version and time. When ground truth arrives, join it back to these logs to measure real-world performance and to build retraining datasets."
    }
   ],
   "walkthrough": {
    "image": "academy/code-task-tuning.webp",
    "title": "Bounded task-aware model settings",
    "source": "model_tuning.py",
    "lines": "20–50",
    "alt": "Real Goks Python from model_tuning.py lines 20 to 50 showing task profiles, local context and online output limits.",
    "caption": "Real code from this repository: runtime settings are bounded by task profile so a deployment cannot drift into unsafe or unbounded behaviour.",
    "credit": "",
    "points": [
     "Task profiles define explicit limits per use case (local context window, online output budget) instead of one global setting.",
     "Local settings are capped (num_ctx max 8192) so a long conversation cannot exhaust memory unexpectedly.",
     "Online output budgets are capped (max 2048) to keep latency and cost predictable in production.",
     "The pattern generalises: production ML systems encode operational limits in code, not in tribal knowledge, so deployments stay bounded and auditable."
    ]
   },
   "pitfalls": [
    "Deploying without logging inputs and predictions, so drift and errors cannot be diagnosed after the fact.",
    "Assuming a model stays accurate forever. Without monitoring, degradation is discovered by users, not by the system.",
    "Retraining on drifted data without investigating the cause, which can bake a pipeline bug or a changed population into the new model."
   ],
   "stretch": {
    "task": "Design a monitoring plan for a deployed churn-prediction model. List: what you would log, what drift signals you would watch, what alert thresholds you would set, and what your response plan would be for each alert type.",
    "hint": "Log features, predictions, confidence, version, timestamp. Watch feature distributions, prediction rate, and delayed ground-truth accuracy.",
    "solution": "Logging:\n- Every request: timestamp, model version, input features, prediction, confidence.\n- Join delayed ground truth (actual churn 30 days later) to measure real accuracy.\n\nDrift signals:\n1. Feature drift: compare incoming feature distributions to training baseline (KS test or PSI).\n2. Prediction drift: track the rate of positive predictions; a sudden change signals a shifted population.\n3. Performance drift: when ground truth arrives, compare predicted vs actual accuracy over time.\n\nAlert thresholds:\n- Feature drift: alert if KS p-value < 0.01 for any key feature, or PSI > 0.2.\n- Prediction rate: alert if positive rate shifts more than 2 standard deviations from the baseline.\n- Accuracy: alert if rolling 30-day accuracy drops more than 5 percentage points below launch accuracy.\n\nResponse plan:\n- Feature drift: investigate cause (pipeline bug? new user segment? seasonal change?). Fix or retrain.\n- Prediction drift: check for data issues; if legitimate, retrain on recent data.\n- Accuracy drop: roll back to the previous model version if available; retrain and re-validate before redeploying.\n\nThe plan turns monitoring into action, not just dashboards."
   },
   "interview": [
    {
     "q": "What is data drift and how is it different from concept drift?",
     "a": "Data drift (covariate shift) is when the distribution of input features changes, but the relationship between inputs and outputs stays the same. Concept drift is when the relationship itself changes: the same input now maps to a different output. Data drift can often be detected without labels; concept drift requires ground truth to notice."
    },
    {
     "q": "Why log model version with every prediction?",
     "a": "Version logging lets you attribute performance to a specific model, compare versions over time, roll back correctly, and reproduce a decision for audit. Without it, you cannot tell whether a performance change is due to the model, the data or the environment."
    },
    {
     "q": "What is the first step when a deployed model's accuracy drops?",
     "a": "First investigate, do not immediately retrain. Check for data pipeline bugs, distribution shifts, or external changes (seasonality, policy changes). Diagnose the cause, then decide: fix the pipeline, retrain on corrected data, roll back, or adjust the threshold. Retraining without diagnosis can bake the root cause into the new model."
    }
   ]
  }
 },
 "engineering": {
  "Git and version control": {
   "deepDive": [
    "Git is a distributed version control system: every developer has a full copy of the project history, and changes are recorded as commits — snapshots of the project with a message, author and timestamp. Commits form a graph of branches and merges. Version control lets you experiment safely (branches), undo mistakes (revert or reset), collaborate without overwriting each other (merge and rebase), and answer 'who changed this and why?' (blame and log).",
    "Professional Git practice centres on small, focused commits with clear messages, meaningful branch names, and pull requests that review changes before they reach the main branch. Conflicts happen when two branches change the same lines; resolving them deliberately (rather than accepting one side blindly) preserves both intents. Understanding the difference between working directory, staging area and repository is the key mental model: you stage specific changes, then commit the staged snapshot. Commands like git status, git diff and git log are your instruments for staying in control."
   ],
   "steps": [
    "Start with git status and git diff before committing, so you know exactly what changed.",
    "Stage specific files or hunks (git add -p) rather than everything blindly.",
    "Write commit messages that explain why the change was made, not just what changed.",
    "Use feature branches and pull requests; review, then merge with a strategy that keeps history readable."
   ],
   "examples": [
    {
     "title": "The core commit workflow",
     "code": "git status                # see what changed\ngit diff                  # inspect unstaged changes\ngit add src/learning-academy.js   # stage one file\ngit commit -m \"feat(academy): add lesson depth rendering\"\ngit log --oneline -5      # confirm the history",
     "output": "On branch feat/learning-depth\nChanges to be committed:\n  modified:   src/learning-academy.js\n\n[feat/learning-depth a1b2c3d] feat(academy): add lesson depth rendering\n 1 file changed, 42 insertions(+)",
     "note": "The commit message follows the conventional format: type(scope): summary. 'feat' for a feature, 'fix' for a bug, 'docs' for documentation. The scope tells reviewers which area changed."
    },
    {
     "title": "Branching and merging",
     "code": "git switch -c fix/sql-timeout    # create and switch to a branch\n# ... make changes ...\ngit add academy_sql.py\ngit commit -m \"fix(sql): add query timeout guard\"\ngit switch main\ngit merge --no-ff fix/sql-timeout -m \"Merge fix/sql-timeout\"",
     "output": "Switched to a new branch 'fix/sql-timeout'\n[fix/sql-timeout d4e5f6a] fix(sql): add query timeout guard\nMerge made by the 'ort' strategy.\n academy_sql.py | 8 ++++++++\n 1 file changed, 8 insertions(+)",
     "note": "--no-ff keeps a merge commit even for fast-forwards, making the branch's purpose visible in history. Some teams prefer squash merges; the choice is a team convention, but consistency matters."
    }
   ],
   "walkthrough": {
    "image": "academy/code-release-compatibility.webp",
    "title": "Goks and legacy release asset names",
    "source": "release_updates.py",
    "lines": "13–31",
    "alt": "Real Goks Python from release_updates.py lines 13 to 31 showing Goks asset names and legacy WorkspaceGoks fallback names.",
    "caption": "Real code from this repository: release compatibility is encoded as data, so old and new client versions can coexist.",
    "credit": "",
    "points": [
     "The mapping lists both new Goks-* asset names and legacy WorkspaceGoks-* names, with priority for the new names.",
     "Older installed clients still look for legacy asset names, so the publisher keeps both available.",
     "Encoding compatibility rules in code (not memory) means the updater's behaviour is testable and reviewable.",
     "This is version-control thinking applied to releases: every published artifact is a versioned, backward-compatible contract."
    ]
   },
   "pitfalls": [
    "Committing large binaries or generated files that bloat the repository forever. Use .gitignore and store artifacts elsewhere.",
    "Writing vague commit messages like 'fix' or 'update'. Future readers (including you) need to know why the change was made.",
    "Force-pushing to a shared branch, which rewrites history and breaks other people's clones. Force-push only your own feature branches, and coordinate."
   ],
   "stretch": {
    "task": "Create a repository, make three commits on a feature branch (one feature, one fix, one docs change), then merge it to main with a merge commit. Finally, use git log --oneline --graph to visualise the history and explain each commit's role.",
    "hint": "Use git switch -c, make small edits between commits, and git merge --no-ff to keep the branch visible.",
    "solution": "git init my-project\ngit switch -c feat/user-profile\n# edit 1: add profile page\ngit add . && git commit -m \"feat(profile): add user profile page\"\n# edit 2: fix a bug\ngit add . && git commit -m \"fix(profile): validate email before save\"\n# edit 3: docs\ngit add . && git commit -m \"docs(profile): document profile fields\"\ngit switch main\ngit merge --no-ff feat/user-profile -m \"Merge feat/user-profile\"\ngit log --oneline --graph\n\n# Expected graph:\n# *   merge commit\n# |\n# * docs(profile): document profile fields\n# * fix(profile): validate email before save\n# * feat(profile): add user profile page\n\n# Each commit has a clear type and scope, and the merge commit makes the\n# feature branch visible in history for future reviewers."
   },
   "interview": [
    {
     "q": "What is the difference between git pull and git fetch?",
     "a": "git fetch downloads commits and branches from the remote without changing your working directory, so you can inspect what changed before integrating. git pull fetches and then merges (or rebases) into your current branch immediately. Fetch is safer when you want to review remote changes first; pull is convenient when you trust the remote state."
    },
    {
     "q": "What is a merge conflict and how do you resolve one?",
     "a": "A conflict occurs when two branches change the same lines of a file and Git cannot auto-merge. Git marks the conflicted region with <<<<<<<, ======= and >>>>>>> markers. Resolution means editing the file to keep the intended combination of both changes, then staging and committing. The skill is understanding both intents, not just picking one side."
    },
    {
     "q": "Why write small, focused commits?",
     "a": "Small commits are easier to review, easier to revert if something goes wrong, and produce a history that tells a coherent story. A commit that mixes a feature, a bugfix and a refactor forces reviewers to context-switch and makes bisecting bugs harder. One logical change per commit is the professional norm."
    }
   ]
  },
  "APIs, HTTP and JSON": {
   "deepDive": [
    "An API (Application Programming Interface) is a contract that lets one program talk to another. Web APIs use HTTP: the client sends a request (method, path, headers, optional body) and the server returns a response (status code, headers, body). Methods express intent: GET reads, POST creates, PUT/PATCH updates, DELETE removes. Status codes summarise outcomes: 2xx success, 3xx redirection, 4xx client error (bad request, unauthorised, not found), 5xx server error. JSON is the common body format: a language-independent text format of objects, arrays, strings, numbers, booleans and null.",
    "Designing and consuming APIs well means treating them as contracts. Endpoints should be predictable (/orders/123), methods should match intent, errors should be structured and informative, and authentication should be explicit (tokens, not URLs). When consuming an API, validate responses, handle non-2xx statuses gracefully, and never assume fields exist. When designing, version your API, document every endpoint, and keep responses stable so clients do not break. The Goks release updater is a real example: it reads GitHub's release JSON, selects assets by name, and falls back to legacy names — a contract encoded in code."
   ],
   "steps": [
    "Identify the resource and the action: choose the method (GET/POST/PUT/DELETE) and the path.",
    "Send the request with correct headers (Content-Type: application/json) and a well-formed body.",
    "Check the status code first, then parse the body; handle 4xx and 5xx with clear messages.",
    "Validate response fields before using them, and log failures for diagnosis."
   ],
   "examples": [
    {
     "title": "A GET request and JSON response",
     "code": "import httpx\n\nresponse = httpx.get(\"https://api.example.com/orders/123\",\n                     headers={\"Accept\": \"application/json\"}, timeout=10)\nprint(\"Status:\", response.status_code)\nif response.status_code == 200:\n    order = response.json()\n    print(\"Order:\", order[\"id\"], order[\"status\"], order[\"total\"])\nelse:\n    print(\"Error:\", response.status_code, response.text[:200])",
     "output": "Status: 200\nOrder: 123 paid 45.90",
     "note": "The client checks the status code before parsing. A 404 or 500 would produce a clear error message instead of a crash. The Accept header tells the server the client wants JSON."
    },
    {
     "title": "A POST request with a JSON body",
     "code": "import httpx\n\npayload = {\"product_id\": 42, \"quantity\": 2, \"note\": \"gift wrap\"}\nresponse = httpx.post(\"https://api.example.com/orders\",\n                      json=payload,\n                      headers={\"Authorization\": \"Bearer <token>\"},\n                      timeout=10)\nprint(\"Status:\", response.status_code)\nif response.status_code == 201:\n    print(\"Created:\", response.json()[\"id\"])\nelse:\n    print(\"Failed:\", response.status_code, response.json().get(\"error\"))",
     "output": "Status: 201\nCreated: ORD-789",
     "note": "The json= parameter serialises the dict and sets Content-Type automatically. 201 means 'created'. The Authorization header carries the token; tokens belong in headers, never in URLs."
    }
   ],
   "walkthrough": {
    "image": "academy/code-release-compatibility.webp",
    "title": "Release asset compatibility in the Goks updater",
    "source": "release_updates.py",
    "lines": "13–31",
    "alt": "Real Goks Python from release_updates.py lines 13 to 31 showing Goks asset names and legacy WorkspaceGoks fallback names.",
    "caption": "Real code from this repository: the updater consumes GitHub's release API and handles both new and legacy asset names.",
    "credit": "",
    "points": [
     "The updater fetches release JSON from the GitHub API and iterates over assets.",
     "Asset names are matched against a priority map: new Goks-* names first, legacy WorkspaceGoks-* names as fallback.",
     "This keeps old installed clients working while new clients get the renamed assets — API compatibility managed as data.",
     "The lesson: treat published API or release contracts as stable interfaces, and encode compatibility rules explicitly so they are testable."
    ]
   },
   "pitfalls": [
    "Trusting response fields without checking they exist. A missing or renamed field should produce a clear error, not a KeyError deep in your code.",
    "Putting secrets (tokens, passwords) in URLs, which leak into logs, proxies and browser history. Use headers.",
    "Ignoring non-2xx status codes and parsing the body anyway. A 500 response may contain HTML or an error object, not the expected data."
   ],
   "stretch": {
    "task": "Write a Python function fetch_order(order_id) that GETs /orders/{id}, returns the parsed JSON on 200, raises a clear error on 404, and re-raises with context on other failures. Then write a second function that POSTs a new order with validation of the response.",
    "hint": "Use httpx, check response.status_code, and raise ValueError or a custom exception with the status and body snippet.",
    "solution": "import httpx\n\nBASE = \"https://api.example.com\"\n\ndef fetch_order(order_id):\n    r = httpx.get(f\"{BASE}/orders/{order_id}\", timeout=10)\n    if r.status_code == 404:\n        raise ValueError(f\"Order {order_id} not found.\")\n    if r.status_code != 200:\n        raise RuntimeError(f\"Unexpected status {r.status_code}: {r.text[:200]}\")\n    return r.json()\n\ndef create_order(payload):\n    required = {\"product_id\", \"quantity\"}\n    missing = required - payload.keys()\n    if missing:\n        raise ValueError(f\"Missing fields: {missing}\")\n    r = httpx.post(f\"{BASE}/orders\", json=payload, timeout=10)\n    if r.status_code != 201:\n        raise RuntimeError(f\"Create failed ({r.status_code}): {r.text[:200]}\")\n    data = r.json()\n    if \"id\" not in data:\n        raise ValueError(\"Response missing order id.\")\n    return data\n\n# Usage:\n# order = fetch_order(123)\n# new = create_order({\"product_id\": 42, \"quantity\": 2})"
   },
   "interview": [
    {
     "q": "What is the difference between PUT and PATCH?",
     "a": "PUT replaces the entire resource at the given path: fields you omit are removed or reset. PATCH applies a partial update: only the fields you send are changed. Use PUT when the client sends the complete new state; use PATCH for targeted changes. Mixing them up causes data loss or unexpected field removal."
    },
    {
     "q": "What do HTTP status codes 401 and 403 mean?",
     "a": "401 Unauthorized means the request lacks valid authentication credentials (or they are invalid) — 'who are you?'. 403 Forbidden means the client is authenticated but does not have permission for the resource — 'you may not do this'. 401 prompts a login; 403 means login is not the fix."
    },
    {
     "q": "Why is JSON preferred over XML or custom formats for APIs?",
     "a": "JSON is lightweight, language-independent and maps directly to common data structures (objects, arrays, scalars), so most languages parse it with built-in libraries. It is human-readable and compact. XML is more verbose and complex; custom formats require bespoke parsers. JSON's simplicity is why it became the default for web APIs."
    }
   ]
  },
  "Testing and debugging": {
   "deepDive": [
    "Tests are executable documentation of expected behaviour. A good test suite answers: 'what should this code do, and does it still do that?' Unit tests check small pieces (a function, a class method) in isolation; integration tests check that components work together; end-to-end tests check full user flows. The value of tests is not just catching bugs — it is enabling safe change. When you refactor, a passing suite tells you the behaviour is preserved.",
    "Debugging is hypothesis-driven investigation, not random poking. The professional loop: reproduce the bug consistently, form a hypothesis about the cause, test the hypothesis (add a log line, set a breakpoint, write a failing test), fix, and add a regression test so the bug cannot return. Reading the error message fully — including the traceback from the bottom — usually reveals the failing line and the actual exception type. Rubber-duck debugging (explaining the code aloud) often exposes the mistake. Tests and debugging are two sides of the same discipline: understanding expected versus actual behaviour."
   ],
   "steps": [
    "Write the test first when fixing a bug: reproduce the failure as a failing test.",
    "Run the test, confirm it fails for the expected reason, then fix the code.",
    "Run the full suite to check the fix did not break anything else.",
    "Keep the new test as a regression guard, and review coverage of edge cases."
   ],
   "examples": [
    {
     "title": "A unit test with unittest",
     "code": "import unittest\n\ndef safe_divide(a, b):\n    if b == 0:\n        return None\n    return a / b\n\nclass TestSafeDivide(unittest.TestCase):\n    def test_divides_normally(self):\n        self.assertEqual(safe_divide(10, 2), 5)\n\n    def test_returns_none_for_zero(self):\n        self.assertIsNone(safe_divide(5, 0))\n\n    def test_handles_floats(self):\n        self.assertAlmostEqual(safe_divide(1, 3), 0.333333, places=4)\n\nif __name__ == \"__main__\":\n    unittest.main()",
     "output": "...\n----------------------------------------------------------------------\nRan 3 tests in 0.001s\n\nOK",
     "note": "Three tests cover the normal case, the edge case (zero divisor) and a float-precision case. assertAlmostEqual handles floating-point comparison. Each test name states the expected behaviour."
    },
    {
     "title": "Debugging with a failing test",
     "code": "# Bug report: 'parse_price returns wrong value for prices with commas'\n# Step 1: reproduce as a failing test\ndef test_parse_price_with_comma():\n    from pricing import parse_price\n    assert parse_price(\"1,299.99\") == 1299.99\n\n# Step 2: run it\n# FAILED: assert 1.0 == 1299.99  (the comma broke parsing)\n\n# Step 3: fix\ndef parse_price(text):\n    return float(text.replace(\",\", \"\"))\n\n# Step 4: re-run — passes. Keep the test as a regression guard.",
     "output": "test_parse_price_with_comma FAILED initially (1.0 != 1299.99).\nAfter the fix: PASSED.\n\nThe failing test documented the bug precisely, and the fix is now protected\nby the same test forever.",
     "note": "The workflow is: reproduce → failing test → fix → green. The test is the specification; the fix is the change that satisfies it."
    }
   ],
   "pitfalls": [
    "Writing tests that assert what the code currently does, including its bugs. Tests must assert what the code should do.",
    "Skipping edge cases: empty input, zero, negative numbers, null, very large values. Bugs live at the boundaries.",
    "Debugging by randomly changing code and re-running. Without a hypothesis, you cannot know which change fixed it or whether a new bug appeared."
   ],
   "stretch": {
    "task": "Write a function classify_grade(score) that returns 'A' for 90+, 'B' for 80-89, 'C' for 70-79, 'D' for 60-69 and 'F' below 60. Write at least six tests covering each grade, the boundaries (89, 90), and invalid input (negative score, score over 100, non-integer).",
    "hint": "Test boundary values explicitly: 89 should be B, 90 should be A. Decide and document what invalid input does (raise ValueError or return a sentinel).",
    "solution": "def classify_grade(score):\n    if not isinstance(score, (int, float)) or isinstance(score, bool):\n        raise TypeError(\"Score must be a number.\")\n    if score < 0 or score > 100:\n        raise ValueError(\"Score must be between 0 and 100.\")\n    if score >= 90: return \"A\"\n    if score >= 80: return \"B\"\n    if score >= 70: return \"C\"\n    if score >= 60: return \"D\"\n    return \"F\"\n\n# Tests:\n# classify_grade(95) == \"A\"\n# classify_grade(90) == \"A\"      # boundary\n# classify_grade(89) == \"B\"      # boundary\n# classify_grade(75) == \"C\"\n# classify_grade(65) == \"D\"\n# classify_grade(59) == \"F\"\n# classify_grade(-1) raises ValueError\n# classify_grade(101) raises ValueError\n# classify_grade(\"A\") raises TypeError\n\n# The boundary tests (89/90, 59/60) catch off-by-one errors,\n# and the invalid-input tests document the contract."
   },
   "interview": [
    {
     "q": "What is the difference between unit and integration tests?",
     "a": "Unit tests check one small piece of code (a function or method) in isolation, with dependencies mocked or minimal. Integration tests check that multiple components work together, such as a database query through the API layer. Unit tests are fast and pinpoint failures; integration tests catch interaction bugs that unit tests miss."
    },
    {
     "q": "What is a regression test?",
     "a": "A regression test is a test written to prevent a specific bug from returning. When you fix a bug, you add a test that reproduces the original failure; if the bug reappears in future changes, the test fails. It converts a one-time fix into a permanent guarantee."
    },
    {
     "q": "How do you debug code you did not write?",
     "a": "Read the code to understand its intent, run it with small inputs to observe behaviour, add logging or breakpoints at key points, and form hypotheses about where expected and actual diverge. Use version history (git blame/log) to understand when and why code changed. Reproduce the bug first; without reproduction, you cannot confirm a fix."
    }
   ]
  },
  "Deployment and basic security": {
   "deepDive": [
    "Deployment is the process of moving code from development to a server where users can reach it. A safe deployment is repeatable, observable and reversible: the same build runs everywhere, logs and metrics show whether it is healthy, and a rollback path exists if something breaks. Common practices include environment configuration via environment variables (never hardcoded secrets), health-check endpoints, blue-green or rolling releases, and automated deployment pipelines that test before shipping.",
    "Basic security protects the application, its data and its users. Core principles: validate and sanitise all input (never trust the client), use parameterised queries to prevent SQL injection, escape output to prevent cross-site scripting (XSS), authenticate and authorise every request, serve over HTTPS, store secrets outside code (environment variables or a secrets manager), and apply the least-privilege principle so each component has only the access it needs. Security is layered: no single control is enough, and defence in depth means an attacker must defeat several independently."
   ],
   "figure": {
    "image": "design/office.webp",
    "alt": "A clean minimalist office with a long desk and soft daylight",
    "caption": "Deployment and security are professional disciplines: like a well-run workspace, a secure system is organised, access-controlled and ready for real work.",
    "credit": "Photo: Roman Bozhko, CC0, via Wikimedia Commons (Unsplash)"
   },
   "steps": [
    "Externalise configuration: secrets and environment-specific values come from environment variables or a secrets manager.",
    "Add a health-check endpoint and automated tests that run before every deployment.",
    "Deploy with a rollback plan: keep the previous version runnable and test the rollback path.",
    "Harden: validate input, use parameterised queries, escape output, enforce HTTPS and least privilege."
   ],
   "examples": [
    {
     "title": "Environment-based configuration",
     "code": "import os\n\n# Good: secrets come from the environment, never from code\nDATABASE_URL = os.environ[\"DATABASE_URL\"]\nSECRET_KEY = os.environ[\"SECRET_KEY\"]\nDEBUG = os.environ.get(\"DEBUG\", \"false\").lower() == \"true\"\n\n# Bad: hardcoded secrets in source\n# DATABASE_URL = \"postgres://user:password@prod-db:5432/app\"\n# SECRET_KEY = \"sk-live-abc123\"\n\nif not DATABASE_URL or not SECRET_KEY:\n    raise RuntimeError(\"Missing required environment configuration.\")",
     "output": "The app starts only when DATABASE_URL and SECRET_KEY are set.\nIn development, DEBUG=true enables detailed errors;\nIn production, DEBUG is false and errors are generic.",
     "note": "Hardcoded secrets end up in version control, logs and backups. Environment variables (or a secrets manager) keep them out of the repository and allow different values per environment."
    },
    {
     "title": "Parameterised queries prevent SQL injection",
     "code": "# Vulnerable: string formatting lets an attacker change the query\n# cursor.execute(f\"SELECT * FROM users WHERE name = '{name}'\")\n# If name = \"' OR '1'='1\", the query returns all users.\n\n# Safe: parameterised query\nimport sqlite3\nconn = sqlite3.connect(\"app.db\")\ncursor = conn.cursor()\ncursor.execute(\"SELECT * FROM users WHERE name = ?\", (name,))\nrows = cursor.fetchall()\n\n# The ? placeholder binds the value as data, never as SQL code.\n# An attacker's input cannot change the query structure.",
     "output": "With the parameterised query, input \"' OR '1'='1\" is treated as a literal\nname to search for, not as SQL. The query returns zero rows (no user has\nthat name) instead of leaking the whole table.",
     "note": "SQL injection is one of the most common vulnerabilities. Parameterised queries (prepared statements) are the primary defence; ORM frameworks use them internally."
    }
   ],
   "walkthrough": {
    "image": "academy/code-task-tuning.webp",
    "title": "Bounded task-aware model settings",
    "source": "model_tuning.py",
    "lines": "20–50",
    "alt": "Real Goks Python from model_tuning.py lines 20 to 50 showing task profiles, local context and online output limits.",
    "caption": "Real code from this repository: deployment configuration is bounded by explicit task profiles rather than open-ended settings.",
    "credit": "",
    "points": [
     "Each task profile declares its own limits: local context window capped at 8192 tokens, online output budgets capped at 2048 tokens.",
     "Bounds are enforced in code, so a misconfigured deployment cannot silently exhaust memory or produce unbounded output.",
     "The pattern is general security thinking: every resource (memory, time, output size) gets an explicit ceiling.",
     "Least privilege and bounded resources are the same idea applied to model runtimes: give each task only what it needs, and no more."
    ]
   },
   "pitfalls": [
    "Committing secrets (API keys, passwords, tokens) to version control. Once pushed, they are in history forever; rotate them immediately if exposed.",
    "Trusting client-side validation alone. A user can bypass the browser and send arbitrary requests; the server must validate everything again.",
    "Deploying without a rollback plan. If the new version fails, you need a fast, tested way back to the previous one."
   ],
   "stretch": {
    "task": "Review a small web app's deployment setup: it hardcodes the database password in source, uses string formatting for SQL queries, runs with DEBUG=true in production, and has no health check. List every security and operations issue and the fix for each.",
    "hint": "Think about secrets, input handling, error disclosure, monitoring and rollback.",
    "solution": "Issues and fixes:\n1. Hardcoded DB password → move to environment variables or a secrets manager; rotate the exposed password immediately.\n2. String-formatted SQL → use parameterised queries or an ORM; this prevents SQL injection.\n3. DEBUG=true in production → set DEBUG=false; detailed error pages leak internals (stack traces, paths, config).\n4. No health check → add /health returning 200 when the app and database are reachable; use it for load-balancer checks and deployment gates.\n5. No rollback plan → keep the previous release deployable; test rollback before each release.\n6. No input validation on the server → validate and sanitise every request server-side, regardless of client checks.\n\nEach fix is a layer: secrets management, injection defence, error hygiene, observability and reversibility."
   },
   "interview": [
    {
     "q": "What is SQL injection and how do you prevent it?",
     "a": "SQL injection is when attacker-controlled input is concatenated into a SQL query, changing its structure (e.g., adding OR '1'='1' to bypass a login). Prevention: use parameterised queries (prepared statements) so input is bound as data, never as SQL code. ORMs and query builders do this internally. Never build SQL with string formatting or concatenation."
    },
    {
     "q": "What is the difference between authentication and authorisation?",
     "a": "Authentication verifies who you are (login, tokens, certificates). Authorisation determines what you are allowed to do (permissions, roles). A user can be authenticated but not authorised for a resource. Both are needed: authentication without authorisation lets any logged-in user access anything; authorisation without authentication has no identity to check."
    },
    {
     "q": "Why should secrets never be in source code?",
     "a": "Source code is copied, cloned, logged, backed up and sometimes made public. A secret in code is effectively public to anyone with repository access or a leak. Secrets belong in environment variables, a secrets manager, or encrypted configuration, and must be rotated if ever exposed. Version control history makes removal insufficient once pushed."
    }
   ]
  }
 },
 "sql": {
  "Tables, rows and columns": {
   "deepDive": [
    "A relational database stores data in tables: each table has named, typed columns and rows (records) that represent one entity or event. The relational model, introduced by E.F. Codd, is built on the idea that data is organised in tables and relationships between tables are expressed through keys, not through pointers or file positions. A primary key uniquely identifies each row; a foreign key references a primary key in another table, creating the relationship.",
    "SQL is the standard language for working with relational databases. The core statement is SELECT: you name the columns you want, the table(s) you want them from, and optionally filter, group and sort. Understanding the logical order of a query (FROM before WHERE before GROUP BY before SELECT before ORDER BY) explains why some clauses can reference aggregates and others cannot. Data types matter: integers, text, dates and booleans behave differently, and the schema enforces them. A well-designed schema prevents many classes of error before they reach the query."
   ],
   "steps": [
    "Identify the entities (tables) and their relationships (keys) before writing queries.",
    "Use SELECT with explicit column names rather than SELECT * in real work.",
    "Check the data types in the schema; convert or cast when a query needs it.",
    "Verify results with COUNT and small LIMIT tests before running full queries."
   ],
   "examples": [
    {
     "title": "Reading a table with explicit columns",
     "code": "SELECT employee_id, employee_name, department, city\nFROM employees\nORDER BY employee_name;",
     "output": "employee_id | employee_name | department | city\n------------+---------------+------------+------\n1           | Ada Nwosu     | Engineering| Lagos\n2           | Chen Wei      | Sales      | Singapore\n3           | Bisi Adeyemi  | Finance    | Abuja\n\n(3 rows)",
     "note": "Explicit column names make the query self-documenting and robust to schema changes. SELECT * would pull every column, including ones the query does not need."
    },
    {
     "title": "Understanding keys in a schema",
     "code": "-- employees table\nCREATE TABLE employees (\n    employee_id INTEGER PRIMARY KEY,\n    employee_name TEXT NOT NULL,\n    department TEXT,\n    city TEXT\n);\n\n-- sales table references employees\nCREATE TABLE sales (\n    sale_id INTEGER PRIMARY KEY,\n    employee_id INTEGER REFERENCES employees(employee_id),\n    product_id INTEGER,\n    quantity INTEGER,\n    sale_date TEXT\n);\n\n-- Each sale row points to exactly one employee\nSELECT e.employee_name, COUNT(s.sale_id) AS sales_made\nFROM employees e\nLEFT JOIN sales s ON s.employee_id = e.employee_id\nGROUP BY e.employee_name;",
     "output": "employee_name | sales_made\n--------------+-----------\nAda Nwosu     | 12\nChen Wei      | 8\nBisi Adeyemi  | 0\n\n(3 rows)",
     "note": "The foreign key employee_id in sales references employees.employee_id. LEFT JOIN keeps employees with zero sales (Bisi), which an INNER JOIN would drop. The PRIMARY KEY guarantees uniqueness."
    }
   ],
   "walkthrough": {
    "image": "academy/code-sql-authorizer.webp",
    "title": "Read-only SQL authoriser in the Academy",
    "source": "academy_sql.py",
    "lines": "56–78",
    "alt": "Real Goks code from academy_sql.py lines 56 to 78 showing SELECT validation and the SQLite authorizer.",
    "caption": "Real code from this repository: the Academy SQL practice is protected by a validation layer and an SQLite authorizer callback.",
    "credit": "",
    "points": [
     "The code first checks that the query is a SELECT statement, rejecting anything that could modify data.",
     "It then installs a SQLite authorizer callback that refuses operations outside a safe allowlist.",
     "This two-layer design means even a crafted query cannot write, delete or read files through the database connection.",
     "The lesson: database access should be restricted by enforcement at the engine level, not only by application checks."
    ]
   },
   "pitfalls": [
    "Using SELECT * in production queries. It pulls unnecessary columns, breaks when the schema changes, and hides which fields you actually need.",
    "Assuming column names are unique across tables. After a JOIN, qualify columns with the table name or alias (employees.name, not just name).",
    "Confusing NULL with zero or empty string. NULL means 'unknown', and comparisons with NULL are unknown, not false."
   ],
   "stretch": {
    "task": "Given the Academy sample database (employees, sales, products), write a query that lists each employee's name, department and city, along with their total sales count. Employees with no sales should still appear with a count of zero.",
    "hint": "Use LEFT JOIN from employees to sales, GROUP BY employee, and COUNT(sale_id).",
    "solution": "SELECT e.employee_name, e.department, e.city, COUNT(s.sale_id) AS sales_count\nFROM employees e\nLEFT JOIN sales s ON s.employee_id = e.employee_id\nGROUP BY e.employee_id, e.employee_name, e.department, e.city\nORDER BY sales_count DESC;\n\n-- Verification:\n-- 1. Row count should equal the number of employees.\n-- 2. Pick one employee with known sales and verify the count by hand.\n-- 3. Employees with no sales show sales_count = 0 (LEFT JOIN + COUNT)."
   },
   "interview": [
    {
     "q": "What is a primary key and what makes a good one?",
     "a": "A primary key uniquely identifies each row in a table and cannot be NULL. A good primary key is stable (never changes), simple (ideally one column), and meaningless to business logic (an ID, not a name or email). Surrogate keys (auto-increment integers or UUIDs) are common because natural keys like email addresses can change."
    },
    {
     "q": "What is a foreign key and why use it?",
     "a": "A foreign key is a column (or set of columns) that references the primary key of another table. It enforces referential integrity: the database refuses to insert a child row pointing to a non-existent parent, and can cascade deletes or updates. Foreign keys make relationships explicit and prevent orphaned data."
    },
    {
     "q": "What is the logical order of a SQL query and why does it matter?",
     "a": "Logically: FROM (and JOINs) → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT. This order explains why WHERE cannot use aggregates (they do not exist yet), why HAVING can, and why SELECT aliases are not available in WHERE. Writing in logical order (or understanding the engine's execution order) prevents confusing errors."
    }
   ]
  },
  "Filter and sort records": {
   "deepDive": [
    "Filtering selects the rows that matter. WHERE applies conditions row by row: comparisons (=, !=, >, <), ranges (BETWEEN, > and <), sets (IN), pattern matching (LIKE), and logical combinations (AND, OR, NOT). NULL requires special handling: IS NULL and IS NOT NULL, because any comparison with NULL is unknown. Filtering happens before grouping and aggregation, so WHERE cannot reference aggregate results — that job belongs to HAVING.",
    "Sorting with ORDER BY controls the output order and is essential for readable results and deterministic pagination. You can sort by multiple columns (ORDER BY department, salary DESC), mix ascending and descending, and sort by expressions or aliases. Understanding index usage matters at scale: a well-designed index on a filtered or sorted column can turn a full table scan into a fast lookup, while a function applied to the column (like LOWER(email) = ...) may prevent index use unless a matching expression index exists."
   ],
   "steps": [
    "State the filtering question in plain English, then translate each condition into SQL.",
    "Use AND for conditions that must all hold, OR for alternatives; parenthesise mixed logic explicitly.",
    "Handle NULLs with IS NULL / IS NOT NULL, never with = NULL.",
    "Add ORDER BY for deterministic output, and check EXPLAIN QUERY PLAN for performance on large tables."
   ],
   "examples": [
    {
     "title": "Multiple conditions with AND, OR and IN",
     "code": "SELECT employee_name, department, city, salary\nFROM employees\nWHERE (department = 'Engineering' OR department = 'Sales')\n  AND salary > 50000\n  AND city IN ('Lagos', 'Abuja')\nORDER BY salary DESC;",
     "output": "employee_name | department  | city  | salary\n--------------+-------------+-------+-------\nAda Nwosu     | Engineering | Lagos | 85000\nBisi Adeyemi  | Finance     | Abuja | 62000\n\n(2 rows)",
     "note": "The parentheses make the OR group explicit: (Engineering OR Sales) AND salary > 50000 AND city IN (...). Without parentheses, AND binds tighter than OR and the logic changes silently."
    },
    {
     "title": "Pattern matching and NULL handling",
     "code": "-- Names starting with 'A'\nSELECT employee_name FROM employees\nWHERE employee_name LIKE 'A%';\n\n-- Rows where city is missing\nSELECT employee_name FROM employees\nWHERE city IS NULL;\n\n-- Combined: active employees in a date range\nSELECT sale_id, quantity FROM sales\nWHERE sale_date BETWEEN '2026-01-01' AND '2026-06-30'\nORDER BY sale_date DESC\nLIMIT 20;",
     "output": "LIKE 'A%' matches Ada, Amara, etc. (the % wildcard means 'any suffix').\nIS NULL returns rows where city was never set.\nBETWEEN is inclusive on both ends; LIMIT caps the result at 20 rows.",
     "note": "LIKE is case-insensitive in SQLite by default but case-sensitive in PostgreSQL; check your database. BETWEEN includes both endpoints, which matters for date ranges."
    }
   ],
   "pitfalls": [
    "Writing = NULL instead of IS NULL. Any comparison with NULL is unknown, so = NULL never matches.",
    "Mixing AND and OR without parentheses. AND has higher precedence, so 'A OR B AND C' means 'A OR (B AND C)', not '(A OR B) AND C'.",
    "Applying functions to indexed columns in WHERE (like LOWER(email) = ...), which can prevent index use and force a full scan on large tables."
   ],
   "stretch": {
    "task": "Write a query that finds employees in the Sales or Marketing department who earn more than 40,000, are located in Lagos or Abuja, and have a non-null city. Sort by salary descending and limit to 10 results. Explain why parentheses matter in your WHERE clause.",
    "hint": "Use IN for department and city, AND to combine, and IS NOT NULL for the city check.",
    "solution": "SELECT employee_name, department, city, salary\nFROM employees\nWHERE department IN ('Sales', 'Marketing')\n  AND salary > 40000\n  AND city IN ('Lagos', 'Abuja')\n  AND city IS NOT NULL\nORDER BY salary DESC\nLIMIT 10;\n\n-- Why parentheses matter:\n-- If you wrote: WHERE department IN (...) OR department = 'HR' AND salary > 40000\n-- AND has higher precedence, so it groups as:\n--   department IN (...) OR (department = 'HR' AND salary > 40000)\n-- which is NOT what you intended. Parenthesise explicitly:\n--   (department IN (...) OR department = 'HR') AND salary > 40000\n-- Explicit parentheses make intent unambiguous and prevent precedence bugs."
   },
   "interview": [
    {
     "q": "What is the difference between WHERE and HAVING?",
     "a": "WHERE filters individual rows before grouping, and cannot use aggregate functions. HAVING filters groups after GROUP BY, and can reference aggregates like COUNT(*) or SUM(amount). Rule of thumb: if the condition mentions an aggregate, it belongs in HAVING; otherwise WHERE is cheaper because it reduces rows earlier."
    },
    {
     "q": "How does NULL behave in comparisons?",
     "a": "NULL represents 'unknown', and any comparison with NULL yields unknown (not true or false). So NULL = NULL is unknown, not true; use IS NULL to test for it. In WHERE, unknown is treated as false, so rows with NULL in the compared column are excluded unless you explicitly use IS NULL or IS NOT NULL."
    },
    {
     "q": "What does LIKE '%word%' do and when is it slow?",
     "a": "LIKE matches a pattern: % means any sequence of characters, _ means one character. '%word%' finds rows containing 'word' anywhere. It is slow on large tables because a leading wildcard prevents index use, forcing a full table scan. For production search, consider full-text indexes or trigram indexes instead."
    }
   ]
  },
  "Aggregate data with GROUP BY": {
   "deepDive": [
    "Aggregate functions collapse many rows into one summary value: COUNT (how many), SUM (total), AVG (average), MIN and MAX (extremes). GROUP BY splits the table into groups sharing the same key values and applies the aggregates to each group, producing one output row per group. This is the backbone of reporting: revenue by region, orders per customer, average salary by department. The SELECT list must contain either grouped columns or aggregates — selecting a bare column that is neither is an error (or silently wrong in some databases).",
    "HAVING filters the grouped results after aggregation, complementing WHERE which filters rows before grouping. A typical pattern: WHERE removes irrelevant rows (only 2026 sales), GROUP BY forms the groups (by product), HAVING keeps meaningful groups (at least 10 orders), and ORDER BY sorts the summary. Understanding the execution order — FROM → WHERE → GROUP BY → HAVING → SELECT → ORDER BY — explains why WHERE cannot use aggregates and why HAVING can. Aggregates over empty groups return NULL (AVG) or 0 (COUNT), which matters for interpretation."
   ],
   "steps": [
    "Decide the grouping key(s): the columns that define each summary row.",
    "Choose aggregates that answer the question: COUNT for volume, SUM for totals, AVG or MEDIAN for typical values.",
    "Add WHERE to filter rows before grouping, and HAVING to filter groups after.",
    "Sanity-check totals: the sum of group sums should equal the grand total (unless rows were filtered)."
   ],
   "examples": [
    {
     "title": "Sales summary by product",
     "code": "SELECT p.product_name,\n       COUNT(s.sale_id) AS sale_count,\n       SUM(s.quantity) AS total_quantity,\n       SUM(s.quantity * p.unit_price) AS total_revenue,\n       ROUND(AVG(s.quantity), 2) AS avg_quantity\nFROM sales s\nINNER JOIN products p ON p.product_id = s.product_id\nGROUP BY p.product_name\nHAVING COUNT(s.sale_id) >= 3\nORDER BY total_revenue DESC;",
     "output": "product_name   | sale_count | total_quantity | total_revenue | avg_quantity\n---------------+------------+----------------+---------------+-------------\nWireless Mouse |         14 |             41 |       1230.00 |        2.93\nUSB-C Hub      |         11 |             28 |       1120.00 |        2.55\nLaptop Stand   |          9 |             18 |        810.00 |        2.00\n\n(3 rows)",
     "note": "HAVING excludes products with fewer than 3 sales, so the averages are based on meaningful samples. The revenue column drives the sort, putting the highest-earning product first."
    },
    {
     "title": "Grouping by multiple columns",
     "code": "SELECT department, city,\n       COUNT(*) AS headcount,\n       ROUND(AVG(salary), 2) AS avg_salary,\n       MIN(salary) AS min_salary,\n       MAX(salary) AS max_salary\nFROM employees\nGROUP BY department, city\nORDER BY department, avg_salary DESC;",
     "output": "department  | city     | headcount | avg_salary | min_salary | max_salary\n------------+----------+-----------+------------+------------+-----------\nEngineering | Lagos    |         4 |  72500.00 |      58000 |      85000\nEngineering | Remote   |         2 |  69000.00 |      65000 |      73000\nSales       | Singapore|         3 |  54000.00 |      48000 |      61000\n\n(3 rows)",
     "note": "Grouping by two columns creates one row per (department, city) pair. The headcount next to avg_salary shows whether an average is based on 2 or 4 people, which changes how much to trust it."
    }
   ],
   "pitfalls": [
    "Selecting a column that is neither in GROUP BY nor inside an aggregate. The result is meaningless (or an error), because the column can vary within a group.",
    "Using WHERE to filter on an aggregate. WHERE runs before grouping; use HAVING for aggregate conditions like COUNT(*) >= 3.",
    "Reporting AVG without the count. An average of 2 orders and an average of 200 orders look identical without the sample size."
   ],
   "stretch": {
    "task": "Write a query that shows, for each city: headcount and average salary, but only for cities with at least 2 employees. Sort by average salary descending.",
    "hint": "GROUP BY city, HAVING COUNT(*) >= 2, and include COUNT and AVG in SELECT.",
    "solution": "SELECT city,\n       COUNT(*) AS headcount,\n       ROUND(AVG(salary), 2) AS avg_salary\nFROM employees\nGROUP BY city\nHAVING COUNT(*) >= 2\nORDER BY avg_salary DESC;\n\n-- Verification:\n-- 1. Every output row has headcount >= 2 (the HAVING filter).\n-- 2. The sum of headcounts across cities should be <= total employees\n--    (cities with 1 employee are excluded).\n-- 3. Check one city by hand: filter employees by that city and compute\n--    the average salary manually.\n\n-- Why HAVING and not WHERE:\n-- WHERE COUNT(*) >= 2 would fail because COUNT is an aggregate,\n-- and WHERE runs before groups exist. HAVING runs after grouping."
   },
   "interview": [
    {
     "q": "What is the difference between WHERE and HAVING in a grouped query?",
     "a": "WHERE filters rows before grouping (it cannot use aggregates). HAVING filters groups after aggregation (it can use COUNT, SUM, AVG). Use WHERE to reduce the input rows cheaply, and HAVING to keep or discard groups based on their aggregates."
    },
    {
     "q": "Why must non-aggregated SELECT columns appear in GROUP BY?",
     "a": "Because within a group, a non-grouped column can have many different values, so the database cannot pick one meaningfully. For example, grouping by department but selecting employee_name would be ambiguous: which employee's name represents the group? Including the column in GROUP BY (or wrapping it in an aggregate) makes the result well-defined."
    },
    {
     "q": "What does COUNT(*) return for a group with no matching rows?",
     "a": "COUNT(*) returns 0 for an empty group, but such a group does not appear in the output unless you use a LEFT JOIN or generate groups explicitly. AVG over zero rows returns NULL. This is why LEFT JOIN plus GROUP BY is the pattern for 'include groups with zero activity'."
    }
   ]
  },
  "Join related tables": {
   "deepDive": [
    "JOINs combine rows from two or more tables based on a related column, usually a foreign key pointing to a primary key. An INNER JOIN keeps only rows with matches on both sides. A LEFT JOIN keeps every row from the left table, adding NULLs where the right table has no match. RIGHT JOIN and FULL OUTER JOIN are the mirrors (though SQLite lacks FULL OUTER JOIN natively). The join condition (ON) specifies how rows match; the join type decides what happens to unmatched rows.",
    "Join cardinality is the key professional concern: a one-to-many join (one employee, many sales) is expected and safe; a many-to-many join (if neither side is unique) multiplies rows silently and inflates every aggregate. Before trusting a join, check that the join key is unique on the expected side, compare row counts before and after, and spot-check one joined row by hand. Multiple joins chain naturally (sales → employees → departments), but each additional join is a chance for row multiplication, so verify counts at every step."
   ],
   "steps": [
    "Identify the relationship and the join keys: which columns link the tables?",
    "Choose the join type based on whether unmatched rows matter (LEFT to keep them, INNER to drop them).",
    "Check cardinality: confirm the key is unique where expected, and compare row counts before/after.",
    "Qualify column names with table aliases to avoid ambiguity, and verify one row by hand."
   ],
   "examples": [
    {
     "title": "INNER JOIN: sales with employee and product names",
     "code": "SELECT e.employee_name,\n       p.product_name,\n       s.quantity,\n       s.sale_date\nFROM sales s\nINNER JOIN employees e ON e.employee_id = s.employee_id\nINNER JOIN products p ON p.product_id = s.product_id\nORDER BY s.sale_date DESC\nLIMIT 5;",
     "output": "employee_name | product_name   | quantity | sale_date\n--------------+----------------+----------+-----------\nAda Nwosu     | Wireless Mouse |        3 | 2026-06-28\nChen Wei      | USB-C Hub      |        2 | 2026-06-27\nBisi Adeyemi  | Laptop Stand   |        1 | 2026-06-26\n\n(3 rows shown of 5)",
     "note": "Each sale row matches exactly one employee and one product (foreign keys to primary keys), so the row count is unchanged. Aliases (s, e, p) keep the query compact and unambiguous."
    },
    {
     "title": "LEFT JOIN: employees including those with no sales",
     "code": "SELECT e.employee_name, e.department,\n       COUNT(s.sale_id) AS sales_count,\n       COALESCE(SUM(s.quantity * p.unit_price), 0) AS total_revenue\nFROM employees e\nLEFT JOIN sales s ON s.employee_id = e.employee_id\nLEFT JOIN products p ON p.product_id = s.product_id\nGROUP BY e.employee_id, e.employee_name, e.department\nORDER BY sales_count DESC;",
     "output": "employee_name | department  | sales_count | total_revenue\n--------------+-------------+-------------+--------------\nAda Nwosu     | Engineering |          12 |      1450.00\nChen Wei      | Sales       |           8 |       920.00\nBisi Adeyemi  | Finance     |           0 |         0.00\n\n(3 rows)",
     "note": "LEFT JOIN keeps Bisi (no sales) with sales_count 0. COALESCE turns the NULL revenue from no-sales rows into 0, so the report shows a real zero instead of a blank. An INNER JOIN would have dropped Bisi entirely."
    }
   ],
   "pitfalls": [
    "Joining on a non-unique key without checking, which multiplies rows and inflates totals silently.",
    "Forgetting that LEFT JOIN + WHERE on the right table's columns can accidentally turn it into an INNER JOIN (the WHERE filters out the NULL rows).",
    "Using ambiguous column names after a JOIN. Always qualify: employees.name, not just name."
   ],
   "stretch": {
    "task": "Write a query that shows each product's name, category, total quantity sold and total revenue, including products that have never been sold (with quantity 0 and revenue 0). Sort by revenue descending. Explain how you would verify the join did not multiply rows.",
    "hint": "Start FROM products and LEFT JOIN to sales. Use COALESCE for the zero case.",
    "solution": "SELECT p.product_name, p.category,\n       COALESCE(SUM(s.quantity), 0) AS total_quantity,\n       COALESCE(SUM(s.quantity * p.unit_price), 0) AS total_revenue\nFROM products p\nLEFT JOIN sales s ON s.product_id = p.product_id\nGROUP BY p.product_id, p.product_name, p.category\nORDER BY total_revenue DESC;\n\n-- Verification that rows were not multiplied:\n-- 1. Each product_id in products is unique (PRIMARY KEY), and each sale\n--    matches at most one product (foreign key), so the join is many-to-one\n--    from sales to products: row count cannot grow.\n-- 2. Compare: SELECT COUNT(*) FROM products vs the number of distinct\n--    product_id values in the output. They should match.\n-- 3. Spot-check one product: filter sales by that product_id, sum quantity\n--    by hand, and compare to the query output.\n\n-- Products with no sales show total_quantity = 0 and total_revenue = 0.00\n-- because LEFT JOIN produces NULL sums, and COALESCE converts them to 0."
   },
   "interview": [
    {
     "q": "When would you use LEFT JOIN instead of INNER JOIN?",
     "a": "Use LEFT JOIN when you need every row from the left table regardless of matches, such as listing all products including unsold ones, or all employees including those with no sales. INNER JOIN drops unmatched rows. The choice changes the population, so state which join you used when reporting results."
    },
    {
     "q": "What is join cardinality and why does it matter?",
     "a": "Cardinality describes how many rows on one side match each row on the other: one-to-one, one-to-many, or many-to-many. Many-to-many joins multiply rows, which silently inflates counts and sums. Checking that the join key is unique on the expected side, and comparing row counts before and after, prevents this classic bug."
    },
    {
     "q": "Why can LEFT JOIN plus a WHERE clause on the right table behave like an INNER JOIN?",
     "a": "LEFT JOIN produces NULLs for unmatched right-table columns. A WHERE condition on a right-table column (e.g., WHERE s.sale_date > '2026-01-01') filters out those NULL rows, because NULL comparisons are unknown. The result is only matched rows — effectively an INNER JOIN. To keep unmatched rows, move the condition into the ON clause."
    }
   ]
  }
 }
}
;
