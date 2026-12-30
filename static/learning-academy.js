(() => {
"use strict";
const $ = id => document.getElementById(id);
const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const courses = [
{id:"python",title:"Python programming",category:"Programming",summary:"Write useful programs, automate work and build the foundation for data science and AI.",skills:["Variables and data types","Conditions and loops","Functions","Files and errors","Object-oriented programming","Testing"],modules:[
{title:"Python basics",lessons:[
{title:"What Python is and how programs run",simple:"Python is a programming language. You write instructions in a file, then the Python interpreter reads and runs them. Python is used for web development, automation, data science and AI.",terms:[["Programming language","A set of words and rules used to give instructions to a computer."],["Interpreter","A program that reads and runs Python code."],["Source code","Instructions written by a developer."]],code:"print(\"Hello, world!\")",practice:"Change the message so the program introduces you by name.",questions:["What is Python used for?","What does the Python interpreter do?"]},
{title:"Variables and data types",simple:"A variable is a name that refers to a value. Values can be text, whole numbers, decimal numbers or True/False. Choosing the right type helps your program work with information correctly.",terms:[["Variable","A named reference to a value."],["String (str)","Text, such as a person's name."],["Integer (int)","A whole number."],["Float","A number that can contain a decimal part."],["Boolean (bool)","A value that is either True or False."]],code:"name = \"Ada\"\nage = 28\nheight = 1.68\nis_student = True\nprint(name, age)",practice:"Create variables for a product name, price and whether it is in stock. Print all three.",questions:["What is a variable?","What is the difference between a string and an integer?"]},
{title:"Conditions and loops",simple:"Conditions let a program choose what to do. Loops repeat instructions. Use if, elif and else to make choices. Use for or while to repeat work.",terms:[["Conditional statement","Code that chooses a path based on a condition."],["Loop","Code that repeats instructions."],["Iteration","One repeat of a loop."],["Indentation","Spaces at the start of a line that show which code belongs together."]],code:"score = 72\nif score >= 70:\n    print(\"Pass\")\nelse:\n    print(\"Try again\")\n\nfor number in range(1, 4):\n    print(number)",practice:"Write a program that checks whether a number is positive, negative or zero, then prints numbers from 1 to 10.",questions:["What is the difference between = and ==?","When would you use a for loop?"]},
{title:"Functions and return values",simple:"A function is a named block of code you can use again. It can accept inputs called parameters and send a result back with return.",terms:[["Function","A reusable block of code that performs a task."],["Parameter","A name listed by a function to receive an input."],["Argument","The actual value passed to a function."],["Return value","The result a function sends back to the code that called it."]],code:"def calculate_total(price, quantity):\n    return price * quantity\n\nprint(calculate_total(250, 3))",practice:"Write a function that accepts a temperature in Celsius and returns Fahrenheit.",questions:["What is the difference between a parameter and an argument?","Why use return instead of only print()?"]}
]}]},
{id:"html",title:"HTML",category:"Web development",summary:"Build the structure and meaning of web pages using the language browsers understand.",skills:["Elements and tags","Page structure","Links and images","Forms","Semantic HTML","Accessibility"],modules:[{title:"Build web pages",lessons:[
{title:"What HTML does",simple:"HTML gives a web page its structure. It tells the browser which parts are headings, paragraphs, links, images and forms. HTML is a markup language, not a programming language.",terms:[["HTML","HyperText Markup Language; the markup language used to structure web content."],["Element","A page part, usually made from tags and content."],["Tag","Markup written inside angle brackets, such as <p>."],["Attribute","Extra information added to an element, such as alt text."]],code:"<!doctype html>\n<html lang=\"en\">\n<head><title>My page</title></head>\n<body>\n  <h1>Hello, world!</h1>\n  <p>I am learning HTML.</p>\n</body>\n</html>",practice:"Create a page with a title, one main heading, two paragraphs and a link.",questions:["What does HTML stand for?","Why is HTML called a markup language?"]},
{title:"Links, images and lists",simple:"Links let people move between pages. Images add visual information. Lists group related items. Add useful alternative text to images so people using screen readers can understand them.",terms:[["Hyperlink","A clickable link to another page or location."],["alt text","A text description of an image for accessibility."],["Ordered list","A list where item order matters."],["Unordered list","A list where item order does not matter."]],code:"<a href=\"https://example.com\">Visit the site</a>\n<img src=\"profile.jpg\" alt=\"Portrait of Ada\">\n<ul><li>Python</li><li>HTML</li></ul>",practice:"Add a link, an image with meaningful alt text and a three-item list.",questions:["What is the purpose of alt text?","When should you use an ordered list?"]},
{title:"Forms and semantic HTML",simple:"Forms collect information from users. Semantic elements describe what a part of the page means. Good structure helps browsers, search engines and assistive technology.",terms:[["Form","A group of controls used to collect information."],["Label","Text that names a form control."],["Semantic HTML","HTML elements chosen for their meaning, not just appearance."],["Accessibility","Making software usable by people with different needs."]],code:"<form>\n  <label for=\"email\">Email address</label>\n  <input id=\"email\" name=\"email\" type=\"email\" required>\n  <button type=\"submit\">Join</button>\n</form>",practice:"Build a contact form with name, email and message fields. Give every field a label.",questions:["Why should form inputs have labels?","What is semantic HTML?"]}
]}]},
{id:"css",title:"CSS",category:"Web development",summary:"Control colours, spacing, layout and responsive behaviour so websites work on different screens.",skills:["Selectors and properties","Box model","Flexbox and Grid","Responsive design","Transitions","Design systems"],modules:[{title:"Style web pages",lessons:[
{title:"What CSS does",simple:"CSS controls how HTML content looks. You can change text, colours, spacing, borders and layout. A CSS rule selects an element and applies style declarations.",terms:[["CSS","Cascading Style Sheets; the language used to style web pages."],["Selector","The part of a CSS rule that chooses which elements to style."],["Property","The style setting you want to change, such as color or padding."],["Declaration","A property and its value, such as color: blue."]],code:"h1 {\n  color: #245b78;\n  font-size: 2rem;\n}\n.card {\n  padding: 16px;\n  border-radius: 12px;\n}",practice:"Create a card style with a background, padding, rounded corners and a heading colour.",questions:["What is a CSS selector?","What is the difference between margin and padding?"]},
{title:"The CSS box model",simple:"Every element is treated like a box. It has content, padding inside the border, a border, and margin outside the border. Understanding this makes spacing easier to control.",terms:[["Box model","The CSS model for content, padding, border and margin."],["Margin","Space outside an element's border."],["Padding","Space between content and its border."],["box-sizing","A setting that controls how width and height are calculated."]],code:"* { box-sizing: border-box; }\n.card {\n  width: 320px;\n  padding: 20px;\n  border: 1px solid #ccc;\n  margin: 16px;\n}",practice:"Make two cards with equal spacing. Change padding and margin and observe the difference.",questions:["Name the four parts of the CSS box model.","Why use box-sizing: border-box?"]},
{title:"Flexbox, Grid and responsive design",simple:"Flexbox arranges items in one main direction. Grid arranges items in rows and columns. Responsive design changes the layout to fit phones, tablets and desktop screens.",terms:[["Flexbox","A CSS layout system for arranging items in a row or column."],["CSS Grid","A layout system for rows and columns."],["Media query","A CSS rule applied only when a condition, such as screen width, is true."],["Responsive design","A design approach that adapts to different screen sizes."]],code:".row { display: flex; gap: 16px; flex-wrap: wrap; }\n.grid {\n  display: grid;\n  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));\n  gap: 16px;\n}",practice:"Create a card layout that shows three columns on a wide screen and one column on a phone.",questions:["When is Flexbox a good choice?","What problem does responsive design solve?"]}
]}]},
{id:"javascript",title:"JavaScript",category:"Web development",summary:"Make websites interactive and learn the core ideas used in modern web applications.",skills:["Variables and functions","Conditions and loops","DOM updates","Events","APIs","Modern JavaScript"],modules:[{title:"JavaScript foundations",lessons:[
{title:"What JavaScript does",simple:"JavaScript is a programming language used to add behaviour to web pages. It can react to clicks, update page content, check forms and communicate with web services called APIs.",terms:[["JavaScript","A programming language used in browsers, servers and other environments."],["DOM","Document Object Model; the browser's structured representation of a web page."],["Event","Something that happens, such as a click or key press."],["API","A defined way for software systems to communicate."]],code:"const button = document.querySelector(\"button\");\nbutton.addEventListener(\"click\", () => {\n  document.querySelector(\"h1\").textContent = \"You clicked!\";\n});",practice:"Make a button that changes a paragraph when clicked.",questions:["What is JavaScript used for?","What does the DOM represent?"]},
{title:"Variables, values and functions",simple:"Use const for a value that will not be reassigned and let for a value that may change. Functions group instructions so you can call them when needed.",terms:[["const","A block-scoped variable that cannot be reassigned."],["let","A block-scoped variable that can be reassigned."],["Function","A reusable block of JavaScript code."],["Scope","The part of a program where a variable can be accessed."]],code:"const price = 120;\nlet quantity = 2;\nfunction totalCost(unitPrice, count) {\n  return unitPrice * count;\n}\nconsole.log(totalCost(price, quantity));",practice:"Write a function that accepts a name and returns a greeting.",questions:["When should you use const or let?","What does return do?"]},
{title:"Events and the DOM",simple:"The browser builds a DOM from your HTML. JavaScript can find elements in that structure and change them. Event listeners run code when a user interacts with the page.",terms:[["querySelector","A method that finds the first element matching a CSS selector."],["Event listener","Code that waits for an event and responds to it."],["Callback","A function passed to another function so it can be called later."]],code:"const form = document.querySelector(\"form\");\nform.addEventListener(\"submit\", (event) => {\n  event.preventDefault();\n  console.log(\"Form submitted\");\n});",practice:"Listen for a form submit and show a success message without reloading the page.",questions:["What is an event listener?","Why might you call preventDefault()?"]}
]}]},
{id:"math",title:"Mathematics and Wolfram Language",category:"Mathematics",formulas:[["Linear function","y = mx + b"],["Quadratic formula","x = (-b ± √(b² - 4ac)) / 2a"],["Power rule (derivative)","d(xⁿ)/dx = n·xⁿ⁻¹"],["Power rule (integral)","∫xⁿ dx = xⁿ⁺¹/(n+1) + C, for n ≠ -1"],["Mean","mean = sum of values / number of values"],["Variance","population variance = sum((x - mean)²) / number of values"],["Dot product","a · b = a₁b₁ + a₂b₂ + … + aₙbₙ"]],summary:"Build the maths used in programming, statistics, data science and machine learning, with Wolfram tools to explore ideas.",skills:["Algebra and functions","Calculus","Linear algebra","Probability and statistics","Numerical methods","Wolfram Language"],modules:[
{title:"Mathematics foundations",lessons:[
{title:"Algebra and functions",simple:"Algebra uses letters to represent numbers. A function takes an input and gives an output using a rule. These ideas help describe patterns, calculate results and understand models.",terms:[["Variable","A symbol that stands for a value that may change."],["Expression","Values, variables and operations combined."],["Equation","A statement that two expressions are equal."],["Function","A rule that maps an input to an output."]],code:"f[x_] := 2 x + 3\nf[4]",practice:"Solve 2x + 3 = 11. Then write a function that doubles an input.",questions:["What is the difference between an expression and an equation?","What does a function do?"]},
{title:"Calculus: change and accumulation",simple:"Calculus studies how things change and how small pieces add up. A derivative measures rate of change. An integral measures accumulated quantity, such as area under a curve.",terms:[["Derivative","A measure of how quickly a function changes."],["Integral","An operation used to measure accumulated quantity."],["Limit","The value a function approaches as its input gets close to a point."]],code:"D[x^2, x]\nIntegrate[2 x, x]",practice:"Use Wolfram Language to differentiate x^3 and integrate 3x^2.",questions:["What does a derivative tell you?","What is an integral used for?"]}
]},
{title:"Math for data and machine learning",lessons:[
{title:"Linear algebra: vectors and matrices",simple:"A vector is an ordered list of numbers. A matrix is a table of numbers. They represent data, transformations and calculations inside many machine learning models.",terms:[["Vector","An ordered collection of numbers."],["Matrix","A rectangular arrangement of numbers in rows and columns."],["Dot product","A calculation that combines two vectors into one number."],["Dimension","The number of values or directions used to describe something."]],code:"v = {1, 2, 3};\nA = {{1, 2}, {3, 4}};\nDot[v, v]\nA . A",practice:"Create two vectors and calculate their dot product. Explain the result.",questions:["What is a vector?","Where are matrices used in machine learning?"]},
{title:"Probability and statistics",simple:"Probability describes how likely an event is. Statistics helps us collect, summarise and reason about data. These topics help data scientists understand uncertainty and avoid misleading conclusions.",terms:[["Probability","A number describing how likely an event is, from 0 to 1."],["Mean","The arithmetic average."],["Median","The middle value after sorting data."],["Variance","A measure of how spread out values are."],["Correlation","A measure of how two variables move together; it does not prove cause and effect."]],code:"data = {2, 4, 4, 6, 9};\nMean[data]\nMedian[data]\nVariance[data]",practice:"Calculate the mean and median of a small dataset. Explain why they can differ.",questions:["What is the difference between mean and median?","Does correlation prove causation?"]}
]},
{title:"Wolfram Language",lessons:[
{title:"Explore maths with Wolfram Language",simple:"Wolfram Language is a programming language for symbolic maths, calculations, data and visualisation. It can solve equations and show graphs, but you should still understand the maths behind its answers.",terms:[["Symbolic computation","Working with mathematical expressions exactly, not only as decimal approximations."],["Plot","A visual graph of a mathematical function."],["Solve","A Wolfram Language function that finds solutions to equations."]],code:"Solve[2 x + 3 == 11, x]\nPlot[x^2, {x, -3, 3}]\nD[x^3, x]",practice:"Solve a linear equation, plot a quadratic function and explain both results in plain English.",questions:["What is symbolic computation?","Why should you explain a computer-generated result?"]}
]}]},
{id:"data-science",title:"Data science with Python",category:"Data science",summary:"Collect, clean, explore, analyse and explain data using common industry tools.",skills:["NumPy and pandas","SQL","Data cleaning","Data visualisation","Exploratory analysis","Reporting"],modules:[{title:"Start working with data",lessons:[
{title:"What data science is",simple:"Data science uses data, maths and programming to answer questions and support decisions. A data scientist does more than run AI tools: they check data quality, choose suitable methods, test ideas and explain results.",terms:[["Dataset","A collection of related data."],["Data analysis","Inspecting and working with data to answer a question."],["Data cleaning","Finding and fixing missing, incorrect or inconsistent data."],["Exploratory data analysis (EDA)","The first careful look at data using summaries and charts."]],code:"import pandas as pd\nsales = pd.read_csv(\"sales.csv\")\nprint(sales.head())\nprint(sales.info())\nprint(sales.describe())",practice:"Open a CSV file and report its row count, columns, missing values and average for one numeric column.",questions:["What does a data scientist do?","Why clean data before analysis?"]},
{title:"NumPy arrays and pandas tables",simple:"NumPy helps you work with arrays of numbers. pandas helps you work with table-shaped data, such as CSV files, with rows and columns.",terms:[["Array","A structured collection of values, often used for numerical work."],["DataFrame","A table of rows and columns in pandas."],["Series","A single labelled column of data in pandas."],["Vectorisation","Applying an operation to many values at once."]],code:"import numpy as np\nimport pandas as pd\nvalues = np.array([10, 20, 30])\ndf = pd.DataFrame({\"score\": values})\nprint(df[\"score\"].mean())",practice:"Create a DataFrame with names and scores. Find the average and sort the rows.",questions:["What is a pandas DataFrame?","Why use NumPy arrays?"]},
{title:"SQL and data queries",simple:"SQL is a language for asking questions about data stored in relational databases. You can select rows, filter results, join tables and calculate summaries.",terms:[["Database","An organised collection of data."],["Table","Data arranged in rows and columns."],["Query","A request for information or an action in a database."],["JOIN","A SQL operation that combines related rows from tables."]],code:"SELECT department, AVG(salary) AS average_salary\nFROM employees\nWHERE active = TRUE\nGROUP BY department\nORDER BY average_salary DESC;",practice:"Write a query that counts customers in each city and sorts cities from highest to lowest.",questions:["What is a SQL JOIN?","Why use GROUP BY?"]},
{title:"Charts and explaining results",simple:"A chart should help someone understand a result. Choose a chart that fits the question, label it clearly and explain what it does and does not show.",terms:[["Data visualisation","Showing data in charts or other visual forms."],["Outlier","A value unusually far from most other values."],["Dashboard","Charts and key measures used to monitor a topic."],["Data storytelling","Explaining what data shows, why it matters and what action may follow."]],code:"import matplotlib.pyplot as plt\nmonths = [\"Jan\", \"Feb\", \"Mar\"]\nsales = [12, 18, 15]\nplt.bar(months, sales)\nplt.title(\"Sales by month\")\nplt.xlabel(\"Month\")\nplt.ylabel(\"Sales\")\nplt.show()",practice:"Choose a chart for monthly sales and write three sentences explaining the main pattern.",questions:["How do you choose a chart?","Why should charts have labels and units?"]}
]}]},
{id:"machine-learning",title:"Machine learning foundations",category:"AI and machine learning",summary:"Understand how models learn from examples, how to test them and how to use them responsibly.",skills:["Training data","Supervised learning","Unsupervised learning","Model evaluation","scikit-learn","Deep learning foundations"],modules:[{title:"Understand machine learning",lessons:[
{title:"What machine learning means",simple:"Machine learning builds computer systems that learn patterns from examples. A model is trained using data, then tested on data it has not seen. Results depend on the data, the method and how carefully you test it.",terms:[["Machine learning (ML)","Methods that let a computer learn patterns from data."],["Model","A learned mathematical pattern used to make predictions."],["Training data","Examples used to teach a model."],["Feature","An input value used by a model."],["Label","The correct answer supplied for a supervised training example."]],code:"from sklearn.tree import DecisionTreeClassifier\nmodel = DecisionTreeClassifier(random_state=42)\nmodel.fit(X, y)\npredictions = model.predict(new_data)",practice:"Describe a house-price prediction problem. Name three possible features and the target.",questions:["What is a model?","What is the difference between a feature and a label?"]},
{title:"Supervised and unsupervised learning",simple:"Supervised learning uses examples with known answers. Classification predicts a category; regression predicts a number. Unsupervised learning looks for patterns without supplied answers.",terms:[["Supervised learning","Learning from examples that include the correct answer."],["Unsupervised learning","Finding structure in data without known answer labels."],["Classification","Predicting a category, such as spam or not spam."],["Regression","Predicting a numeric value, such as a price."],["Clustering","Grouping similar data points together."]],code:"from sklearn.model_selection import train_test_split\nfrom sklearn.ensemble import RandomForestClassifier\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)\nmodel = RandomForestClassifier(random_state=42)\nmodel.fit(X_train, y_train)",practice:"Classify spam detection, house-price prediction and customer grouping as classification, regression or clustering.",questions:["What is the difference between classification and regression?","When might clustering be useful?"]},
{title:"Training, testing and overfitting",simple:"A model should work on new examples, not only the examples it studied. Overfitting happens when a model learns the training data too closely and performs poorly on new data.",terms:[["Training set","Data used to fit a model."],["Test set","Separate data used to estimate performance on unseen examples."],["Overfitting","When a model learns training details too closely and does not generalise."],["Generalisation","How well a model works on new data."],["Data leakage","When information that should not be available enters model training or evaluation."]],code:"from sklearn.metrics import accuracy_score\npredictions = model.predict(X_test)\nprint(accuracy_score(y_test, predictions))",practice:"Explain why testing a model on the same data used to train it can give a misleading score.",questions:["What is overfitting?","What is data leakage and why is it dangerous?"]},
{title:"From a model to a real project",simple:"A real machine learning project includes a clear problem, reliable data, a baseline, model training, fair evaluation, documentation and a plan to monitor the model after release.",terms:[["Baseline","A simple starting method used to compare more complex models."],["Pipeline","A repeatable series of data preparation and model steps."],["Deployment","Making a model available in an application or service."],["Monitoring","Checking a live model for errors, changing data and falling performance."]],code:"# Record the problem and success measure\n# Record where the data came from\n# Explain cleaning and train/test split\n# Compare a baseline with your chosen model\n# Record test results and known limits",practice:"Write a project plan for predicting whether a customer may leave a service. Include risks and how you would measure success.",questions:["Why do we need a baseline?","What should be monitored after deployment?"]}
]},{title:"Advanced model development",lessons:[
{title:"Confusion matrix and classification metrics",simple:"A classification model can make different kinds of mistakes. A confusion matrix counts correct and incorrect predictions. Precision tells you how often positive predictions are correct. Recall tells you how many real positive cases were found. Choose metrics based on the cost of each mistake.",terms:[["Confusion matrix","A table comparing predicted classes with actual classes."],["Precision","True positives divided by all predicted positives."],["Recall","True positives divided by all actual positives."],["F1 score","The harmonic mean of precision and recall."],["Threshold","The score boundary used to turn a probability into a class prediction."]],code:"from sklearn.metrics import classification_report, confusion_matrix\nprint(confusion_matrix(y_test, predictions))\nprint(classification_report(y_test, predictions, zero_division=0))",practice:"For a fraud detector, explain whether missing a real fraud case or wrongly blocking a normal payment is more costly. Choose suitable metrics and explain why.",questions:["What is the difference between precision and recall?","When can accuracy hide poor model performance?"]},
{title:"Cross-validation and data pipelines",simple:"A single train/test split can give an unstable result. Cross-validation repeats training and validation on different parts of the training data. A pipeline keeps preparation steps and the model together so each step is fitted only on the training part of each split.",terms:[["Cross-validation","A method that evaluates a model across multiple training and validation splits."],["Stratification","Keeping class proportions similar across data splits."],["Pipeline","A sequence of data preparation and model steps that can be fitted and evaluated together."],["Data leakage","When information from outside the training process improperly affects model fitting or evaluation."]],code:"from sklearn.pipeline import make_pipeline\nfrom sklearn.impute import SimpleImputer\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.linear_model import LogisticRegression\nfrom sklearn.model_selection import cross_val_score\nmodel = make_pipeline(SimpleImputer(), StandardScaler(), LogisticRegression(max_iter=1000))\nscores = cross_val_score(model, X, y, cv=5, scoring=\"f1\")\nprint(scores.mean())",practice:"Explain why you should fit an imputer and scaler inside a pipeline instead of preparing the full dataset before cross-validation.",questions:["What problem does cross-validation help with?","How can preprocessing cause data leakage?"]},
{title:"Class imbalance and decision thresholds",simple:"Some datasets contain many examples of one class and very few of another. A model can appear accurate by mostly predicting the common class. Review class counts, use suitable metrics, and choose a decision threshold based on the real costs of errors.",terms:[["Class imbalance","A situation where some target classes have far fewer examples than others."],["Resampling","Changing the training data distribution by over-sampling or under-sampling."],["Decision threshold","The score cut-off used to assign a predicted class."],["Calibration","How closely predicted probabilities match observed outcome frequencies."]],code:"from sklearn.metrics import precision_recall_curve\nprobabilities = model.predict_proba(X_test)[:, 1]\nprecision, recall, thresholds = precision_recall_curve(y_test, probabilities)\nprint(\"Candidate thresholds:\", thresholds[:5])",practice:"Plan how to evaluate a fraud model when only 1% of transactions are fraud. Include a baseline, metrics and threshold review.",questions:["Why can accuracy be misleading with rare classes?","Why should a decision threshold reflect the cost of errors?"]},
{title:"Deployment, drift and model monitoring",simple:"A model can become less useful after release because real-world data or user behaviour changes. Monitor input quality, prediction rates, error rates when labels become available, latency and group-level performance. Keep a safe way to investigate and roll back changes.",terms:[["Data drift","A change in the distribution of model inputs over time."],["Concept drift","A change in the relationship between inputs and the outcome."],["Model monitoring","Ongoing checks of model quality, safety and service performance."],["Rollback","Returning to a previously working version after a problem."]],code:"# Record model version and training data reference\n# Monitor input quality, latency and prediction rates\n# Compare performance when trusted labels arrive\n# Investigate drift before retraining or replacing a model",practice:"Write a monitoring checklist for a deployed customer churn model. Include a drift signal, a quality measure and a rollback condition.",questions:["What is the difference between data drift and concept drift?","Why should a deployed model have a rollback plan?"]}
]}]},
{id:"engineering",title:"Professional developer skills",category:"Software engineering",summary:"Learn the tools and habits used to build, test, work with teams and release reliable software.",skills:["Git and GitHub","Command line","APIs and JSON","Databases","Testing and debugging","Deployment and security"],modules:[{title:"Work like a developer",lessons:[
{title:"Git and version control",simple:"Git records changes to your project. It lets you see what changed, return to earlier versions and work with other developers without passing files around by hand.",terms:[["Version control","A system for recording and managing file changes."],["Repository","A project folder tracked by Git."],["Commit","A saved record of a set of changes."],["Branch","A separate line of work used to make changes safely."],["Merge","Combining changes from one branch into another."]],code:"git status\ngit add .\ngit commit -m \"Add contact form\"\ngit push",practice:"Create a small project, make a change, commit it and explain what the commit records.",questions:["What problem does version control solve?","What is a Git branch?"]},
{title:"APIs, HTTP and JSON",simple:"An API lets software systems exchange information. A web API often uses HTTP requests and sends data in JSON format. Your application should check responses and handle errors.",terms:[["API","A defined interface that lets software systems communicate."],["HTTP","The protocol used to exchange web requests and responses."],["Endpoint","A specific API address that performs an operation or returns data."],["JSON","A text format for structured data."],["Status code","A number that describes the result of an HTTP request."]],code:"fetch(\"/api/status\")\n  .then(response => {\n    if (!response.ok) throw new Error(\"Request failed\");\n    return response.json();\n  })\n  .then(data => console.log(data))\n  .catch(error => console.error(error));",practice:"Read an API response and identify its endpoint, status code and JSON fields.",questions:["What is an API endpoint?","What does an HTTP 404 status mean?"]},
{title:"Testing and debugging",simple:"Testing checks whether software behaves as expected. Debugging is finding and fixing the cause of a problem. Good developers test normal cases and unusual cases.",terms:[["Test case","Inputs and expected results used to check behaviour."],["Unit test","A test for one small part of a program."],["Regression test","A test that checks an old feature still works after a change."],["Debugging","Finding and fixing the cause of a software problem."]],code:"def add(a, b):\n    return a + b\n\ndef test_add():\n    assert add(2, 3) == 5\n    assert add(-1, 1) == 0",practice:"Write tests for a function that checks whether a number is even. Include zero and a negative number.",questions:["What is a regression test?","Why test edge cases?"]},
{title:"Deployment and basic security",simple:"Deployment makes software available for people to use. Before release, check configuration, logs, backups, permissions and security. Keep secrets out of source code and give each part only the access it needs.",terms:[["Deployment","Releasing software into an environment where it can be used."],["Environment variable","A setting supplied to a program from its environment."],["Authentication","Checking who a user or system is."],["Authorisation","Checking what an authenticated user is allowed to do."],["Least privilege","Giving a user or program only the access it needs."]],code:"# Keep secrets outside source code.\n# Read API keys from a secure environment setting.",practice:"Make a release checklist for a small web app. Include tests, secrets, permissions and rollback.",questions:["What is the difference between authentication and authorisation?","Why should secrets not be committed to Git?"]}
]}]}
];

const dataCourse = courses.find(c => c.id === "data-science");
dataCourse.modules.push(
{title:"Intermediate data analysis",lessons:[
{title:"Data quality and missing values",simple:"Before trusting a dataset, check whether values are missing, duplicated, wrongly typed or outside expected ranges. Record every change so another analyst can understand and repeat your work.",terms:[["Missingness","Values that are absent from a dataset."],["Duplicate","A repeated record that may distort counts or totals."],["Data validation","Checks that values follow expected rules."],["Imputation","A method for filling missing values, with assumptions recorded."]],code:"import pandas as pd\ndf = pd.read_csv('orders.csv')\nprint(df.isna().sum())\nprint(df.duplicated().sum())\nprint(df.dtypes)\n# Check impossible values before deciding how to handle them",practice:"Create a data-quality checklist for a customer table. Include missing email addresses, duplicate customer IDs and invalid dates.",questions:["Why should you inspect missing values before filling them?","When should a duplicate row be removed?"]},
{title:"Grouping, joining and reshaping data",simple:"Real analysis often combines tables and summarises groups. Use groupby for summaries, merge to join related tables and pivot tables to reshape results. Check row counts before and after joins.",terms:[["Aggregation","Combining many values into a summary such as a sum or average."],["Merge","Combining DataFrames using related columns."],["Cardinality","How many matching rows a key can have on each side of a join."],["Pivot table","A summary that rearranges values into rows and columns."]],code:"summary = orders.groupby('region', as_index=False).agg(\n    revenue=('amount', 'sum'),\n    order_count=('order_id', 'nunique')\n)\nreport = summary.merge(regions, on='region', how='left')\nprint(report)",practice:"Join an orders table to a customers table. Explain the join key and how you would detect unexpected row multiplication.",questions:["What is the difference between an inner and left join?","Why check row counts after a merge?"]},
{title:"Exploratory data analysis and statistics",simple:"Exploratory data analysis helps you understand distributions, unusual values and relationships before making claims. Use summary statistics and charts together. A correlation is not proof that one thing caused another.",terms:[["Distribution","The pattern of values in a variable."],["Median","The middle value after sorting observations."],["Standard deviation","A measure of how spread out values are around their mean."],["Correlation","A measure of how two variables change together."],["Confounding variable","A factor related to both variables that can distort an apparent relationship."]],code:"print(df['revenue'].describe())\nprint(df[['revenue', 'discount']].corr())\n# Plot distributions and inspect unusual values before interpreting",practice:"Compare mean and median for a skewed sales column. Explain which better describes a typical order and why.",questions:["What does a high standard deviation tell you?","Why does correlation not prove causation?"]},
{title:"Build a reproducible analysis",simple:"A professional analysis can be repeated by another person. Keep raw data unchanged, document cleaning steps, use clear names, set random seeds where needed and record software versions and data sources.",terms:[["Reproducibility","The ability to repeat an analysis and obtain consistent results."],["Data provenance","A record of where data came from and how it changed."],["Notebook","A document combining code, explanation and results."],["Version pinning","Recording exact dependency versions to reduce environment changes."]],code:"from pathlib import Path\nimport pandas as pd\nRAW = Path('data/raw/orders.csv')\nOUT = Path('data/processed/orders_clean.csv')\ndf = pd.read_csv(RAW)\n# Validate and document each cleaning decision\nOUT.parent.mkdir(parents=True, exist_ok=True)\ndf.to_csv(OUT, index=False)",practice:"Plan a folder structure for raw data, cleaned data, notebooks, reports and source code. State which files should be version-controlled.",questions:["Why keep raw data unchanged?","What information belongs in a data provenance record?"]}
]},
{title:"Advanced data science",lessons:[
{title:"Statistical inference and confidence intervals",simple:"A sample gives an estimate about a larger group. Statistical inference describes uncertainty around that estimate. A confidence interval is produced by a method that, over repeated samples, captures the true value at its stated rate; it is not a probability statement about one fixed interval.",terms:[["Population","The full group a study aims to understand."],["Sample","The observations collected from the population."],["Sampling bias","A systematic difference between the sample and target population."],["Confidence interval","A range produced by a method with a stated long-run coverage rate."],["Hypothesis test","A procedure for evaluating data against a stated null model."]],code:"from scipy import stats\nimport numpy as np\nsample = np.array([12, 14, 13, 15, 11, 16, 14])\nmean = sample.mean()\nsem = stats.sem(sample)\ninterval = stats.t.interval(0.95, df=len(sample)-1, loc=mean, scale=sem)\nprint(mean, interval)",practice:"Design a sampling plan for estimating average delivery time. Identify possible sources of sampling bias and explain what your interval can and cannot say.",questions:["What is the difference between a population and a sample?","What does a 95% confidence procedure mean over repeated samples?"]},
{title:"Experiment design and A/B testing",simple:"An experiment compares outcomes under controlled conditions. Define one primary metric before starting, assign participants fairly, estimate the sample size and avoid repeatedly checking results until something looks significant.",terms:[["Random assignment","Using chance to place participants into groups."],["Control group","The comparison group that does not receive the tested change."],["Treatment","The change or intervention being evaluated."],["Statistical power","The chance that a test detects an effect of a specified size when it exists."],["Practical significance","Whether an effect is large enough to matter in the real world."]],code:"# Define hypothesis and primary metric before launch\n# Randomly assign eligible users\n# Track guardrail metrics and sample size\n# Analyse only after the planned stopping rule",practice:"Plan an A/B test for a new checkout button. Include a hypothesis, primary metric, guardrail metric and stopping rule.",questions:["Why should you choose the primary metric before an experiment?","How can repeated peeking mislead an A/B test?"]},
{title:"Time-series analysis and forecasting",simple:"Time-series data is collected over time. Check the time interval, missing periods, seasonality and sudden changes before forecasting. Compare a forecast with a simple baseline and evaluate it on later time periods.",terms:[["Trend","A long-term direction in a time series."],["Seasonality","A pattern that repeats at a known time interval."],["Stationarity","A property where key statistical characteristics do not change over time."],["Forecast horizon","How far into the future a prediction extends."],["Backtesting","Evaluating a forecasting method on historical periods not used to fit it."]],code:"from sklearn.metrics import mean_absolute_error\n# Split chronologically: never shuffle future observations into training\n# Compare predictions with a naive last-value baseline\nmae = mean_absolute_error(actual, forecast)\nprint('MAE:', mae)",practice:"Create a monthly sales forecasting plan. Describe seasonality, a naive baseline and a chronological test period.",questions:["Why should time-series splits preserve time order?","What is a naive forecast baseline?"]},
{title:"Responsible data practice and privacy",simple:"Data work can affect real people. Collect only what is needed, protect identifiers, control access, document limitations and check whether a result creates unfair outcomes. Do not publish private or identifiable records.",terms:[["Data minimisation","Collecting only the data needed for a clear purpose."],["De-identification","Reducing the ability to link data to a person; it does not guarantee anonymity."],["Access control","Limiting who can view or change data."],["Fairness assessment","Checking whether errors or outcomes differ across relevant groups."],["Data retention","How long data is kept and when it is safely deleted."]],code:"# Document purpose, lawful basis and retention\n# Remove or protect direct identifiers\n# Restrict access and log sensitive operations\n# Test error rates across relevant groups",practice:"Write a privacy and fairness checklist for a model that helps prioritise customer support requests.",questions:["Why is removing names not always enough to anonymise data?","What is data minimisation?"]}
]}
);

courses.push({
id:"sql",title:"SQL and databases",category:"Data skills",summary:"Learn to read, filter, group and join data with safe, read-only SQL practice.",
skills:["Tables and rows","SELECT and WHERE","Sorting and limits","Aggregate functions","GROUP BY and HAVING","INNER JOIN and LEFT JOIN"],
modules:[{title:"SQL foundations",lessons:[
{title:"Tables, rows and columns",simple:"A database stores organised information in tables. A table has columns that describe each field and rows that hold individual records. SQL is the language used to ask questions about relational data.",terms:[["Relational database","A database that stores related information in tables."],["Table","A collection of rows with the same named columns."],["Primary key","A column or set of columns that uniquely identifies a row."],["SQL","Structured Query Language, used with relational databases."]],code:"SELECT employee_name, department\nFROM employees;",practice:"Run the example, then change the selected columns to show each employee's city.",questions:["What is the difference between a row and a column?","What does a primary key identify?"]},
{title:"Filter and sort records",simple:"SELECT chooses the columns to show. WHERE keeps only rows that match a condition. ORDER BY sorts the result, and LIMIT controls how many rows are returned.",terms:[["WHERE","Filters rows using a condition."],["ORDER BY","Sorts result rows."],["LIMIT","Restricts the number of returned rows."],["Predicate","A condition that evaluates to true or false."]],code:"SELECT employee_name, city, salary\nFROM employees\nWHERE salary >= 50000\nORDER BY salary DESC\nLIMIT 5;",practice:"Find employees in Lagos and sort them by salary from highest to lowest.",questions:["Which clause filters rows?","How do you sort highest values first?"]},
{title:"Aggregate data with GROUP BY",simple:"Aggregate functions calculate a result from several rows. GROUP BY creates one result group for each value or combination of values. HAVING filters groups after the calculation.",terms:[["Aggregate function","A function such as COUNT, SUM, AVG, MIN or MAX that summarises rows."],["GROUP BY","Groups rows that share the same values."],["HAVING","Filters grouped results."],["NULL","A marker for missing or unknown data, not the number zero."]],code:"SELECT department, COUNT(*) AS staff_count, ROUND(AVG(salary), 2) AS average_salary\nFROM employees\nGROUP BY department\nHAVING COUNT(*) >= 2\nORDER BY average_salary DESC;",practice:"Count sales by product and calculate total quantity sold.",questions:["How is HAVING different from WHERE?","What does COUNT(*) count?"]},
{title:"Join related tables",simple:"A JOIN combines rows from related tables. An INNER JOIN keeps matching rows. A LEFT JOIN keeps every row from the left table and adds matching data from the right table when it exists.",terms:[["JOIN","Combines rows from two or more tables."],["INNER JOIN","Returns rows with a match on both sides."],["LEFT JOIN","Keeps every left-side row, even when no right-side match exists."],["Join key","The columns used to match related records."]],code:"SELECT employees.employee_name, sales.sale_date, products.product_name, sales.quantity\nFROM sales\nINNER JOIN employees ON sales.employee_id = employees.employee_id\nINNER JOIN products ON sales.product_id = products.product_id\nORDER BY sales.sale_date;",practice:"Join sales to employees and show each employee's sales count. Check that your joins do not multiply rows unexpectedly.",questions:["What happens to unmatched rows in an INNER JOIN?","Why should you check row counts after a JOIN?"]}
]}]});
const storageKey="workspacegoks:learning-progress:v1";
const locationKey="workspacegoks:academy-location:v1";
let progress={},activeCourse="python",activeLesson="",searchTerm="";
try{progress=JSON.parse(localStorage.getItem(storageKey)||"{}")||{};}catch(_){}
const courseEntries=c=>c.modules.flatMap((m,moduleIndex)=>m.lessons.map((lesson,lessonIndex)=>({course:c,module:m,moduleIndex,lesson,lessonIndex})));
const allLessons=()=>courses.flatMap(c=>c.modules.flatMap(m=>m.lessons.map(l=>({course:c,module:m,lesson:l}))));
const key=(c,l)=>c.id+":"+l.title;
const done=(c,l)=>!!progress[key(c,l)];
const stats=c=>{const a=c.modules.flatMap(m=>m.lessons);return {total:a.length,done:a.filter(l=>done(c,l)).length};};
const current=()=>courses.find(c=>c.id===activeCourse)||courses[0];
const find=(cid,title)=>{const c=courses.find(x=>x.id===cid);if(!c)return null;return courseEntries(c).find(e=>e.lesson.title===title)||null;};
function save(){try{localStorage.setItem(storageKey,JSON.stringify(progress));}catch(_){}}
function saveLocation(){try{localStorage.setItem(locationKey,JSON.stringify({course:activeCourse,lesson:activeLesson}));}catch(_){}}
function restoreLocation(){try{const saved=JSON.parse(localStorage.getItem(locationKey)||"null");if(saved&&find(saved.course,saved.lesson)){activeCourse=saved.course;activeLesson=saved.lesson;return true;}}catch(_){}return false;}
function list(){
  const q=searchTerm.trim().toLowerCase();
  const matches=courses.filter(c=>{
    const text=[c.title,c.category,c.summary,c.skills.join(" "),...c.modules.flatMap(m=>[m.title,...m.lessons.flatMap(l=>[l.title,l.simple])])].join(" ").toLowerCase();
    return text.includes(q);
  });
  const groups=new Map();
  matches.forEach(c=>{if(!groups.has(c.category))groups.set(c.category,[]);groups.get(c.category).push(c);});
  $("academy-course-list").innerHTML=[...groups.entries()].map(([category,items])=>'<div class="academy-course-group"><span class="academy-course-group-label">'+esc(category)+'</span>'+items.map(c=>{
    const s=stats(c),pct=s.total?Math.round(s.done/s.total*100):0;
    return '<button class="academy-course '+(c.id===activeCourse?'is-active':'')+'" type="button" data-course="'+esc(c.id)+'" aria-pressed="'+(c.id===activeCourse)+'"><span class="academy-course-top"><strong>'+esc(c.title)+'</strong><span>'+pct+'%</span></span><span class="academy-course-meta">'+s.done+' of '+s.total+' lessons</span><span class="academy-progress"><i style="width:'+pct+'%"></i></span></button>';
  }).join("")+'</div>').join("")||'<p class="academy-muted">No courses or lessons match that search.</p>';
}
function lessonDepth(cid,title){const bank=window.GoksLessonDepth||{};const course=bank[cid];return course&&typeof course==="object"&&course[title]?course[title]:null;}
function depthText(d){
 if(!d)return "";
 const parts=[],add=v=>{if(typeof v==="string"&&v.trim())parts.push(v);};
 const deep=Array.isArray(d.deepDive)?d.deepDive:(d.deepDive?[d.deepDive]:[]);
 deep.forEach(add);
 (d.steps||[]).forEach(add);
 (d.examples||[]).forEach(x=>{add(x.title);add(x.code);add(x.output);add(x.note);});
 (d.pitfalls||[]).forEach(add);
 if(d.stretch){add(d.stretch.task);add(d.stretch.hint);add(d.stretch.solution);}
 (d.interview||[]).forEach(x=>{add(x.q);add(x.a);});
 if(d.walkthrough){add(d.walkthrough.title);add(d.walkthrough.alt);add(d.walkthrough.caption);(d.walkthrough.points||[]).forEach(add);}
 if(d.figure){add(d.figure.alt);add(d.figure.caption);add(d.figure.credit);}
 return parts.join(" ");
}
function depthAsset(path){const value=String(path||"");if(/^https?:/i.test(value)||value.startsWith("data:")||value.startsWith("/"))return value;return "/static/assets/"+value.replace(/^\.?\//,"");}
function depthFigure(figure,cls){
 if(!figure||!figure.image)return "";
 const caption=figure.caption||figure.credit?'<figcaption>'+esc(figure.caption||"")+(figure.credit?' <span class="academy-credit">'+esc(figure.credit)+'</span>':'')+'</figcaption>':"";
 return '<figure class="'+cls+'"><img src="'+esc(depthAsset(figure.image))+'" alt="'+esc(figure.alt||"")+'" loading="lazy" decoding="async">'+caption+'</figure>';
}
function renderDepth(entry){
 const host=$("academy-lesson-depth");if(!host)return;
 const d=lessonDepth(entry.course.id,entry.lesson.title);
 if(!d){host.hidden=true;host.innerHTML="";return;}
 host.hidden=false;
 const deep=Array.isArray(d.deepDive)?d.deepDive:(d.deepDive?[d.deepDive]:[]);
 let html="";
 if(deep.length)html+='<section class="academy-block academy-depth-section"><h3>Deep dive</h3><div class="academy-depth-prose">'+deep.map(p=>'<p>'+esc(p)+'</p>').join("")+'</div></section>';
 if(d.figure)html+='<section class="academy-block academy-depth-section">'+depthFigure(d.figure,"academy-figure")+'</section>';
 if(d.steps&&d.steps.length)html+='<section class="academy-block academy-depth-section"><h3>How to work through it</h3><ol class="academy-depth-steps">'+d.steps.map(s=>'<li>'+esc(s)+'</li>').join("")+'</ol></section>';
 if(d.examples&&d.examples.length)html+='<section class="academy-block academy-depth-section"><h3>More worked examples</h3><div class="academy-example-grid">'+d.examples.map((ex,i)=>'<article class="academy-example"><span class="academy-example-kicker">Example '+(i+1)+'</span><h4>'+esc(ex.title||"")+'</h4><pre class="academy-code academy-example-code"><code>'+esc(ex.code||"")+'</code></pre><div class="academy-example-output"><strong>Output</strong><pre>'+esc(ex.output||"")+'</pre></div><p>'+esc(ex.note||"")+'</p></article>').join("")+'</div></section>';
 if(d.walkthrough)html+='<section class="academy-block academy-depth-section"><h3>Real code from this repository</h3><div class="academy-walkthrough-head"><strong>'+esc(d.walkthrough.title||"")+'</strong>'+(d.walkthrough.source?'<span>'+esc(d.walkthrough.source)+(d.walkthrough.lines?' · lines '+esc(d.walkthrough.lines):'')+'</span>':'')+'</div>'+depthFigure({image:d.walkthrough.image,alt:d.walkthrough.alt,caption:d.walkthrough.caption,credit:d.walkthrough.credit},"academy-walkthrough-figure")+(d.walkthrough.points&&d.walkthrough.points.length?'<ul class="academy-walkthrough-points">'+d.walkthrough.points.map(p=>'<li>'+esc(p)+'</li>').join("")+'</ul>':'')+'</section>';
 if(d.pitfalls&&d.pitfalls.length)html+='<section class="academy-block academy-depth-section"><h3>Common mistakes and how to avoid them</h3><ul class="academy-pitfalls">'+d.pitfalls.map(p=>'<li>'+esc(p)+'</li>').join("")+'</ul></section>';
 if(d.stretch)html+='<section class="academy-block academy-depth-section academy-stretch"><h3>Stretch task</h3><p>'+esc(d.stretch.task||"")+'</p><details><summary>Hint</summary><p>'+esc(d.stretch.hint||"")+'</p></details><details><summary>Worked solution and explanation</summary><pre class="academy-code"><code>'+esc(d.stretch.solution||"")+'</code></pre></details></section>';
 if(d.interview&&d.interview.length)html+='<section class="academy-block academy-depth-section"><h3>Interview questions with model answers</h3><div class="academy-interview">'+d.interview.map(qa=>'<details class="academy-interview-item"><summary>'+esc(qa.q||"")+'</summary><p>'+esc(qa.a||"")+'</p></details>').join("")+'</div></section>';
 host.innerHTML=html;
}
function lessonView(entry,keepActivities){
 const c=entry.course,m=entry.module,l=entry.lesson;
 if(!keepActivities)renderActivities(entry);
 const entries=courseEntries(c),position=entries.findIndex(e=>e.lesson.title===l.title);
 const depth=lessonDepth(c.id,l.title);
 const wordCount=[l.simple,l.practice,l.code,(l.terms||[]).map(t=>t[0]+" "+t[1]).join(" "),(l.questions||[]).join(" "),depthText(depth)].join(" ").trim().split(/\s+/).length;
 const minutes=Math.max(1,Math.round(wordCount/180));
 $("academy-lesson-title").textContent=l.title;
 $("academy-lesson-module").textContent="Module "+(entry.moduleIndex+1)+" · "+m.title;
 $("academy-lesson-meta").textContent="Lesson "+(position+1)+" of "+entries.length+" · "+minutes+" min read";
 $("academy-lesson-simple").textContent=l.simple;
 $("academy-lesson-terms").innerHTML=l.terms.map(t=>'<div class="academy-term"><strong>'+esc(t[0])+'</strong><span>'+esc(t[1])+'</span></div>').join("");
 $("academy-lesson-code").textContent=l.code;
 $("academy-lesson-practice").textContent=l.practice;
 $("academy-lesson-questions").innerHTML=l.questions.map(q=>'<li>'+esc(q)+'</li>').join("");
 renderDepth(entry);
 const mark=$("academy-mark-done"),complete=done(c,l);
 mark.textContent=complete?"Completed ✓":"Mark lesson complete";
 mark.setAttribute("aria-pressed",String(complete));
 mark.classList.toggle("is-done",complete);
 const prev=entries[position-1],next=entries[position+1],prevBtn=$("academy-prev-lesson"),nextBtn=$("academy-next-lesson");
 prevBtn.disabled=!prev; nextBtn.disabled=!next;
 prevBtn.dataset.lesson=prev?prev.lesson.title:"";
 nextBtn.dataset.lesson=next?next.lesson.title:"";
 $("academy-prev-lesson-title").textContent=prev?prev.lesson.title:"Start of course";
 $("academy-next-lesson-title").textContent=next?next.lesson.title:"End of course";
 document.querySelectorAll(".academy-lesson").forEach(b=>{
  const active=b.dataset.lesson===l.title;
  b.classList.toggle("is-active",active);
  if(active)b.setAttribute("aria-current","true");else b.removeAttribute("aria-current");
 });
 const materials=document.querySelector(".academy-materials"); if(materials)materials.open=false;
 $("academy-copy-example").textContent="Copy example";
}
function renderModules(c){
 $("academy-modules").innerHTML=c.modules.map((m,i)=>{
  const completed=m.lessons.filter(l=>done(c,l)).length,percent=m.lessons.length?completed/m.lessons.length*100:0;
  return '<section class="academy-module"><div class="academy-module-head"><div><span class="academy-module-kicker">Module '+(i+1)+'</span><h3>'+esc(m.title)+'</h3></div><span class="academy-module-count">'+completed+'/'+m.lessons.length+'</span></div><span class="academy-module-bar"><i style="width:'+percent+'%"></i></span><div class="academy-lesson-list">'+m.lessons.map(l=>{
   const isActive=l.title===activeLesson,isDone=done(c,l);
   return '<button type="button" class="academy-lesson '+(isActive?'is-active ':'')+(isDone?'is-done':'')+'" data-lesson="'+esc(l.title)+'"'+(isActive?' aria-current="true"':'')+'><span class="academy-lesson-check">'+(isDone?'✓':'')+'</span><span class="academy-lesson-label">'+esc(l.title)+'</span><span class="academy-lesson-arrow">›</span></button>';
  }).join("")+'</div></section>';
 }).join("");
}
function courseView(keepActivities){
 const c=current(),s=stats(c);
 $("academy-course-category").textContent=c.category;
 $("academy-course-title").textContent=c.title;
 $("academy-course-summary").textContent=c.summary;
 $("academy-course-count").textContent=s.done+" of "+s.total+" lessons completed";
 $("academy-course-modules").textContent=c.modules.length+" module"+(c.modules.length===1?"":"s");
 $("academy-module-count").textContent=c.modules.length+" module"+(c.modules.length===1?"":"s")+" · "+s.total+" lessons";
 $("academy-download-formulas").hidden=!c.formulas;
 $("academy-skills").innerHTML=c.skills.map(x=>"<span>"+esc(x)+"</span>").join("");
 const entry=find(c.id,activeLesson)||find(c.id,c.modules[0].lessons[0].title);
 if(entry){activeLesson=entry.lesson.title;renderModules(c);lessonView(entry,keepActivities);}
}
function render(keepActivities){list();courseView(keepActivities);const a=allLessons(),d=a.filter(x=>done(x.course,x.lesson)).length,percent=a.length?Math.round(d/a.length*100):0;$("academy-overall-progress").textContent=d+" of "+a.length+" lessons completed";$("academy-overall-pct").textContent=percent+"%";$("academy-overall-bar").style.width=percent+"%";const bar=document.querySelector(".academy-total .academy-progress");if(bar)bar.setAttribute("aria-valuenow",String(percent));saveLocation();}
function setCourse(id){const c=courses.find(x=>x.id===id);if(!c)return;activeCourse=id;activeLesson=c.modules[0].lessons[0].title;searchTerm="";$("academy-search").value="";render();}
function saveMarkdown(filename,body){const url=URL.createObjectURL(new Blob([body],{type:"text/markdown;charset=utf-8"}));const a=document.createElement("a");a.href=url;a.download=filename;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}
function depthMarkdown(d){
 if(!d)return "";
 const fence="```",parts=[];
 const deep=Array.isArray(d.deepDive)?d.deepDive:(d.deepDive?[d.deepDive]:[]);
 if(deep.length)parts.push("### Deep dive\n\n"+deep.join("\n\n"));
 if(d.figure)parts.push("### Real-world picture\n\n!["+(d.figure.alt||"")+"]("+depthAsset(d.figure.image)+")\n\n"+(d.figure.caption||"")+(d.figure.credit?" — "+d.figure.credit:""));
 if(d.steps&&d.steps.length)parts.push("### How to work through it\n\n"+d.steps.map((s,i)=>(i+1)+". "+s).join("\n"));
 (d.examples||[]).forEach((ex,i)=>{parts.push("### Worked example "+(i+1)+": "+(ex.title||"")+"\n\n"+fence+"\n"+(ex.code||"")+"\n"+fence+"\n\n**Output**\n\n"+fence+"\n"+(ex.output||"")+"\n"+fence+"\n\n"+(ex.note||""));});
 if(d.walkthrough){const w=d.walkthrough,extra=[];if(w.source)extra.push("Source: "+w.source+(w.lines?" lines "+w.lines:""));if(w.points&&w.points.length)extra.push(w.points.map(p=>"- "+p).join("\n"));parts.push("### Real code walkthrough: "+(w.title||"")+"\n\n!["+(w.alt||"")+"]("+depthAsset(w.image)+")\n\n"+extra.join("\n\n"));}
 if(d.pitfalls&&d.pitfalls.length)parts.push("### Common mistakes\n\n"+d.pitfalls.map(p=>"- "+p).join("\n"));
 if(d.stretch)parts.push("### Stretch task\n\n"+(d.stretch.task||"")+"\n\n**Hint:** "+(d.stretch.hint||"")+"\n\n**Worked solution:**\n\n"+fence+"\n"+(d.stretch.solution||"")+"\n"+fence);
 if(d.interview&&d.interview.length)parts.push("### Interview questions with model answers\n\n"+d.interview.map(qa=>"**Q: "+(qa.q||"")+"**\n\nA: "+(qa.a||"")).join("\n\n"));
 return parts.length?"\n\n"+parts.join("\n\n")+"\n":"";
}
function lessonMarkdown(e){const l=e.lesson;const depth=lessonDepth(e.course.id,l.title);return "## "+l.title+"\n\n### Simple explanation\n"+l.simple+"\n\n### Industry terms\n"+l.terms.map(t=>"- **"+t[0]+":** "+t[1]).join("\n")+"\n\n### Example\n\n"+l.code+"\n\n### Practice\n"+l.practice+"\n\n### Questions you may be asked\n"+l.questions.map(q=>"- "+q).join("\n")+"\n"+depthMarkdown(depth);}
function download(){const e=find(activeCourse,activeLesson);if(!e)return;saveMarkdown(e.course.id+"-"+e.lesson.title.toLowerCase().replace(/[^a-z0-9]+/g,"-")+".md","# "+e.lesson.title+"\n\nCourse: "+e.course.title+"\nModule: "+e.module.title+"\n\n"+lessonMarkdown(e));}
function downloadCoursePack(){const c=current();const sections=c.modules.flatMap(m=>m.lessons.map(l=>({course:c,module:m,lesson:l})));const body="# "+c.title+"\n\n"+c.summary+"\n\n"+sections.map(e=>"## Module: "+e.module.title+"\n\n"+lessonMarkdown(e)).join("\n---\n\n");saveMarkdown(c.id+"-course-pack.md",body);}
function downloadFormulaSheet(){const c=current();if(!c.formulas)return;const body="# Mathematics reference sheet\n\n"+c.formulas.map(f=>"- **"+f[0]+":** "+f[1]).join("\n")+"\n\n## Wolfram Language reminders\n\n- Differentiate: D[expression, variable]\n- Integrate: Integrate[expression, variable]\n- Solve equations: Solve[equation, variable]\n- Plot a function: Plot[expression, {variable, min, max}]\n\nCheck the meaning and assumptions behind each result.";saveMarkdown("mathematics-formula-sheet.md",body);}

const quizBank = {
python:[["What does a Python function return when it has no return statement?","None","0","False",0],["Which type stores True or False?","str","bool","float",1],["Which keyword starts a function definition?","func","define","def",2]],
html:[["What does semantic HTML describe?","The meaning of page structure","Only colours","Server logic",0],["What should an informative image have?","A random filename","Useful alt text","A CSS animation",1]],
css:[["Which layout is designed for rows and columns?","CSS Grid","HTML","JSON",0],["What is padding?","Space outside the border","Space inside the border","Text size",1]],
javascript:[["Which method listens for a click?","addEventListener","querySelectorAllText","onStyle",0],["Which keyword declares a value that cannot be reassigned?","var","const","repeat",1]],
"data-science":[["What should you check before trusting a dataset?","Only its file name","Missing values, duplicates and types","Only the first row",1],["Does correlation prove causation?","Yes, always","No","Only for large datasets",1],["Why check row counts after a join?","To detect unexpected row multiplication","To change column colours","To remove all nulls",0],["What does a 95% confidence interval describe?","A range from a method with stated long-run coverage","A 95% chance that this fixed interval contains the truth","The full range of all possible values",0],["Why should an A/B test have a stopping rule?","To stop when the result looks exciting","To reduce misleading repeated checks","To guarantee a positive result",1],["How should time-series data be split for testing?","Shuffle all rows randomly","Train on later dates and test on earlier dates","Train on earlier dates and test on later dates",2]],
"machine-learning":[["What is overfitting?","Model performs well on unseen data","Model memorises training details and generalises poorly","Model has no features",1],["What is data leakage?","A chart has no title","Test information improperly enters training","A CSV is compressed",1],["What does precision measure?","The share of predicted positives that are truly positive","The share of all actual positives found","The average training time",0],["Why use cross-validation?","To evaluate a model across several training and validation splits","To make a model always accurate","To remove the need for a test set",0]],
math:[["What does a derivative measure?","Rate of change","Total row count","Text length",0],["What is a vector?","A single word","An ordered list of values","A database server",1]],
engineering:[["What is a Git commit?","A saved change record","A web address","A database query",0],["Authentication checks…","What a user can do","Who a user is","How fast a server is",1]],sql:[["Which SQL clause filters rows?","WHERE","ORDER BY","GROUP BY",0],["Which function counts rows?","SUM","COUNT","ROUND",1],["Which join keeps every row from the left table?","INNER JOIN","LEFT JOIN","CROSS JOIN",1],["Which clause filters grouped results?","WHERE","HAVING","LIMIT",1]]
};
const projectBank = {
python:[["Personal expense tracker","Read expenses, categorise them, calculate totals and handle invalid input."],["File organiser","Sort sample files by type, preview planned moves and log actions before applying them."]],
html:[["Accessible profile page","Build a semantic profile page with headings, links, image alt text and keyboard-friendly navigation."]],
css:[["Responsive dashboard","Create a card dashboard that adapts from desktop columns to a single phone column."]],
javascript:[["Interactive task list","Add, complete and remove tasks. Keep the interface keyboard-friendly and handle empty input."]],
"data-science":[["Retail sales analysis","Clean a sample sales dataset, inspect missing values, group revenue by region and write a short findings report."],["Delivery performance study","Join delivery and order tables, compare median delivery times and explain uncertainty and data limits."],["A/B experiment report","Define a hypothesis, primary metric, guardrails, sample plan and a clear interpretation of results."]],
"machine-learning":[["Customer churn model","Build a baseline classifier, split data correctly, compare metrics and explain fairness and privacy risks."],["Time-series forecast","Compare a naive baseline with a forecast using a chronological holdout period."]],
math:[["Model a real pattern","Choose a real-world quantity, define a function, graph it and explain what its parameters mean."]],
engineering:[["Tested REST API","Build a small API client with input validation, error handling and automated tests."]],sql:[["Sales summary","Write a grouped report showing total quantity and sales count for each product."],["Employee performance report","Join employees and sales to compare sales activity by department. Check row counts and explain any missing matches."]]
};

const quizExplanations = {
python:["A function without an explicit return statement returns None. It does not automatically return zero or False.","bool is Python's built-in Boolean type. It stores True or False.","Python uses def to begin a function definition."],
html:["Semantic elements describe the purpose of content, such as main, nav and article.","Useful alt text communicates the meaning of an informative image."],
css:["CSS Grid is designed to place items in rows and columns.","Padding is the space between content and its border. Margin is outside the border."],
javascript:["addEventListener registers a function to respond to an event such as a click.","const prevents reassignment of the variable binding, but does not deeply freeze an object."],
"data-science":["Check missing values, duplicate records, data types and invalid values before analysis.","Correlation alone does not establish cause and effect. Confounding and study design matter.","Unexpected row multiplication can inflate totals and counts after a join.","A 95% confidence interval comes from a method designed to cover the true parameter in 95% of repeated samples under its assumptions.","A planned stopping rule helps prevent misleading conclusions from repeated unplanned significance checks.","Use earlier observations for training and later observations for testing so future information does not leak into the past."],
"machine-learning":["Overfitting means a model learns training examples too closely and performs poorly on new data.","Data leakage occurs when information unavailable at prediction time improperly influences training or evaluation.","Precision is true positives divided by all predicted positives. It answers: when the model says positive, how often is it right?","Cross-validation repeats training and validation across different splits to estimate how stable model performance is."],
math:["A derivative measures how quickly a function changes with respect to its input.","A vector is an ordered collection of values."],
engineering:["A commit records a snapshot of project changes in version control.","Authentication verifies identity. Authorisation determines what that identity may do."]
};
const projectRubrics = {
python:[["Validate input and edge cases","Use clear functions and readable code","Add automated tests and useful errors"],["Preview file changes before applying them","Handle file errors safely","Record actions in a clear log"]],
html:[["Use semantic page structure","Provide labels and meaningful alt text","Support keyboard navigation"]],
css:[["Use Grid or Flexbox appropriately","Adapt to phone and desktop sizes","Keep spacing and contrast consistent"]],
javascript:[["Validate empty and invalid input","Support add, complete and remove actions","Keep interactions keyboard accessible"]],
"data-science":[["State the analysis question and success measure","Check missing values, duplicates and data types","Use suitable summaries and visualisations","Explain findings, limits and privacy"],["Join tables with correct keys","Check row counts and join cardinality","Compare suitable statistics and uncertainty","Write clear conclusions with caveats"],["Write a testable hypothesis","Choose a primary metric and guardrails","Plan random assignment and sample size","Interpret results without overstating certainty"]],
"machine-learning":[["Define a useful baseline","Split data without leakage","Select suitable metrics and compare results","Discuss fairness, privacy and monitoring"],["Keep time order in training and testing","Compare against a naive baseline","Measure forecast errors on later periods","Explain seasonality and limitations"]],
math:[["Define variables and assumptions","Choose a suitable mathematical model","Show calculations or plots","Explain what the result means"]],
engineering:[["Validate inputs and handle errors","Add automated tests for normal and edge cases","Document API behaviour and status codes","Protect secrets and restrict access"]],sql:[["State the business question","Use correct filters, grouping and joins","Check totals and row counts","Explain the result in plain language"]]
};
const quizScoreKey = "workspacegoks:academy-quiz-scores:v1";
function renderProjectCards(course, projects, saved) {
  return projects.map((project, index) => {
    const card=document.createElement("article"); card.className="academy-project-card";
    const completeLabel=document.createElement("label"); completeLabel.className="academy-project";
    const complete=document.createElement("input"); complete.type="checkbox"; complete.dataset.project=String(index);
    complete.checked=!!saved["project:"+course.id+":"+index];
    const summary=document.createElement("span");
    const kicker=document.createElement("span"); kicker.className="academy-project-kicker"; kicker.textContent="Project "+(index+1);
    const title=document.createElement("strong"); title.textContent=project[0];
    const description=document.createElement("small"); description.textContent=project[1];
    summary.append(kicker,title,description); completeLabel.append(complete,summary); card.append(completeLabel);
    const rubric=document.createElement("div"); rubric.className="academy-rubric";
    const rubricTitle=document.createElement("p"); rubricTitle.className="academy-rubric-title"; rubricTitle.textContent="Success criteria"; rubric.append(rubricTitle);
    (projectRubrics[course.id]?.[index]||[]).forEach((criterion,criterionIndex)=>{
      const label=document.createElement("label"), box=document.createElement("input");
      box.type="checkbox"; box.dataset.rubric=index+":"+criterionIndex;
      box.checked=!!saved["rubric:"+course.id+":"+index+":"+criterionIndex];
      label.append(box,document.createTextNode(criterion)); rubric.append(label);
    });
    card.append(rubric);
    const evidenceLabel=document.createElement("label"); evidenceLabel.className="academy-evidence-label";
    evidenceLabel.append(document.createTextNode("Project notes or evidence"));
    const evidence=document.createElement("textarea"); evidence.rows=3; evidence.dataset.evidence=String(index);
    evidence.placeholder="Record what you built, decisions you made and what you learned.";
    evidence.value=saved["evidence:"+course.id+":"+index]||"";
    evidenceLabel.append(evidence); card.append(evidenceLabel);
    return card;
  });
}

const starter = {html:'<main>\n  <h1>My first project</h1>\n  <p>Change this text and run the preview.</p>\n  <button id="hello">Say hello</button>\n  <p id="message"></p>\n</main>',css:'body { font-family: system-ui; padding: 24px; }\nmain { max-width: 520px; margin: auto; }\nbutton { padding: 10px 14px; }',js:'document.querySelector("#hello").addEventListener("click", () => {\n  document.querySelector("#message").textContent = "Great work!";\n});'};
const draftKey = "workspacegoks:academy-drafts:v1";
function renderActivities(entry){
 const c=entry.course, quiz=quizBank[c.id]||[], projects=projectBank[c.id]||[];
 const webPractice=document.querySelector(".academy-practice"), sqlPractice=document.querySelector(".academy-sql-practice"), pythonPractice=document.querySelector(".academy-python-practice");
 if(webPractice)webPractice.hidden=!["html","css","javascript"].includes(c.id);
 if(sqlPractice)sqlPractice.hidden=c.id!=="sql";
 if(pythonPractice)pythonPractice.hidden=!["python","data-science","machine-learning"].includes(c.id);
 const saved=JSON.parse(localStorage.getItem(draftKey)||"{}");
 const pythonStarters={
 python:`name = "Ada"
for number in range(1, 4):
    print(f"Hello, {name}! Number {number}")`,
 functions:`def greet(name):
    """Return a friendly greeting."""
    return f"Hello, {name}!"

print(greet("Ada"))
print(greet("Grace"))`,
 lists:`languages = ["Python", "SQL", "Dart"]
scores = {"math": 90, "science": 85}

for language in languages:
    print("I like", language)

for subject, score in scores.items():
    print(subject, "->", score, "%")`,
 errors:`def safe_divide(a, b):
    try:
        return a / b
    except ZeroDivisionError:
        return "Cannot divide by zero"

print(safe_divide(10, 2))
print(safe_divide(5, 0))`,
 "data-science":`import pandas as pd
sales = pd.DataFrame({"region": ["North", "South", "North"], "revenue": [120, 90, 80]})
print(sales.groupby("region")["revenue"].sum())`,
 "machine-learning":`from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
X = [[20], [25], [40], [45], [60], [65]]
y = [0, 0, 0, 1, 1, 1]
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.33, random_state=42)
model = DecisionTreeClassifier(random_state=42).fit(X_train, y_train)
print("Accuracy:", model.score(X_test, y_test))`
}
 const pythonEditor=$("academy-python-editor");
  if(pythonPractice && !pythonPractice.hidden) refreshPythonStatus();
 if(pythonEditor)pythonEditor.value=saved["python:"+c.id]||pythonStarters[c.id]||pythonStarters.python;
 const pythonExample=$("academy-python-example");
 if(pythonExample&&Object.keys(pythonStarters).includes(c.id))pythonExample.value=c.id;
 const pythonBadge=$("academy-python-exit"); if(pythonBadge)pythonBadge.hidden=true;
 const defaults= c.id==="html"||c.id==="css"||c.id==="javascript" ? starter : starter;
 const draft=saved[c.id]||defaults;
 $("academy-editor-html").value=draft.html; $("academy-editor-css").value=draft.css; $("academy-editor-js").value=draft.js;
 $("academy-code-preview").srcdoc="<!doctype html><html><head><meta charset=\"utf-8\"></head><body><p style=\"font:14px system-ui\">Run your code to see the preview.</p></body></html>";
 $("academy-run-status").textContent="Preview is paused.";
 $("academy-quiz-result").textContent="";
 $("academy-quiz").innerHTML=quiz.map((q,i)=>'<fieldset class="academy-quiz-question"><legend>'+esc((i+1)+". "+q[0])+'</legend>'+[q[1],q[2],q[3]].filter(Boolean).map((v,k)=>'<label><input type="radio" name="academy-q-'+i+'" value="'+k+'"> '+esc(v)+'</label>').join("")+'</fieldset>').join("")+'<button type="button" id="academy-check-quiz">Check answers</button>';
 $("academy-projects").replaceChildren(...renderProjectCards(c,projects,saved));
}
async function refreshPythonStatus(){
 const status=$("academy-python-status"), button=$("academy-run-python");
 if(!status||!button)return;
 status.textContent="Checking Docker and the approved Python image…";
 button.disabled=true;
 try{
  const response=await fetch("/api/academy/python/status",{cache:"no-store"});
  const data=await response.json();
  status.textContent=data.message||"Python setup status is unavailable.";
  button.disabled=!data.available;
 }catch(_){
  status.textContent="Could not check Python setup. Make sure Goks is running.";
  button.disabled=true;
 }
}
function renderPythonOutput(data){
 const output=$("academy-python-output"), badge=$("academy-python-exit");
 output.replaceChildren();
 if(data.stdout)output.append(Object.assign(document.createElement("span"),{className:"academy-stdout",textContent:data.stdout}));
 if(data.stderr)output.append(Object.assign(document.createElement("span"),{className:"academy-stderr",textContent:"\n"+data.stderr}));
 if(!data.stdout&&!data.stderr)output.textContent="(No output)";
 if(badge){badge.hidden=false;badge.textContent="exit "+data.exit_code+" · "+data.duration_ms+" ms";badge.classList.toggle("is-error",data.exit_code!==0);}
}
async function runPythonPractice(){
 const button=$("academy-run-python"), output=$("academy-python-output"), status=$("academy-python-status");
 button.disabled=true; status.textContent="Starting the isolated Python runner…"; output.textContent="";
 const badge=$("academy-python-exit"); if(badge)badge.hidden=true;
 const saved=JSON.parse(localStorage.getItem(draftKey)||"{}"); saved["python:"+activeCourse]=$("academy-python-editor").value; localStorage.setItem(draftKey,JSON.stringify(saved));
 try{
  const response=await fetch("/api/academy/python/run",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({code:$("academy-python-editor").value})});
  const data=await response.json();
  if(!response.ok||!data.ok)throw new Error(data.error||"The exercise could not be run.");
  renderPythonOutput(data);
  status.textContent="Finished · "+data.duration_ms+" ms · exit code "+data.exit_code;
 }catch(error){output.textContent=error.message;status.textContent="Python exercise not completed.";}
 finally{button.disabled=false;}
}
function initPythonPanel(){
 const editor=$("academy-python-editor"), example=$("academy-python-example");
 if(!editor||!example)return;
 const starters={
  python:`name = "Ada"\nfor number in range(1, 4):\n    print(f"Hello, {name}! Number {number}")`,
  functions:`def greet(name):\n    """Return a friendly greeting."""\n    return f"Hello, {name}!"\n\nprint(greet("Ada"))\nprint(greet("Grace"))`,
  lists:`languages = ["Python", "SQL", "Dart"]\nscores = {"math": 90, "science": 85}\n\nfor language in languages:\n    print("I like", language)\n\nfor subject, score in scores.items():\n    print(subject, "->", score, "%")`,
  errors:`def safe_divide(a, b):\n    try:\n        return a / b\n    except ZeroDivisionError:\n        return "Cannot divide by zero"\n\nprint(safe_divide(10, 2))\nprint(safe_divide(5, 0))`,
  "data-science":`import pandas as pd\nsales = pd.DataFrame({"region": ["North", "South", "North"], "revenue": [120, 90, 80]})\nprint(sales.groupby("region")["revenue"].sum())`,
  "machine-learning":`from sklearn.model_selection import train_test_split\nfrom sklearn.tree import DecisionTreeClassifier\nX = [[20], [25], [40], [45], [60], [65]]\ny = [0, 0, 0, 1, 1, 1]\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.33, random_state=42)\nmodel = DecisionTreeClassifier(random_state=42).fit(X_train, y_train)\nprint("Accuracy:", model.score(X_test, y_test))`
 };
 if(Object.keys(starters).includes(activeCourse))example.value=activeCourse;
 example.addEventListener("change",()=>{
  if(!starters[example.value])return;
  editor.value=starters[example.value];
  const store=JSON.parse(localStorage.getItem(draftKey)||"{}"); store["python:"+activeCourse]=editor.value; localStorage.setItem(draftKey,JSON.stringify(store));
  $("academy-python-status").textContent="Example loaded. Press Run Python or Ctrl+Enter.";
 });
 editor.addEventListener("keydown",e=>{
  if((e.ctrlKey||e.metaKey)&&e.key==="Enter"){e.preventDefault();if(!$("academy-run-python").disabled)runPythonPractice();return;}
  if(e.key==="Tab"){e.preventDefault();const s=editor.selectionStart,t=editor.selectionEnd;editor.value=editor.value.slice(0,s)+"    "+editor.value.slice(t);editor.selectionStart=editor.selectionEnd=s+4;}
 });
 $("academy-copy-python-output")?.addEventListener("click",async()=>{
  const text=$("academy-python-output").textContent;
  try{await navigator.clipboard.writeText(text);$("academy-python-status").textContent="Output copied.";}
  catch(_){$("academy-python-status").textContent="Copy is unavailable. Select the output and copy it manually.";}
 });
}
async function runSqlPractice(){
 const button=$("academy-run-sql"), output=$("academy-sql-results"), status=$("academy-sql-status");
 button.disabled=true; status.textContent="Running read-only query…"; output.replaceChildren();
 try{
  const response=await fetch("/api/academy/sql",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({query:$("academy-sql-editor").value})});
  const data=await response.json();
  if(!response.ok||!data.ok)throw new Error(data.error||"The query could not be run.");
  const table=document.createElement("table"),thead=document.createElement("thead"),headRow=document.createElement("tr"),tbody=document.createElement("tbody");
  data.columns.forEach(name=>{const th=document.createElement("th");th.textContent=name;headRow.append(th);});thead.append(headRow);
  data.rows.forEach(row=>{const tr=document.createElement("tr");row.forEach(value=>{const td=document.createElement("td");td.textContent=value===null?"NULL":String(value);tr.append(td);});tbody.append(tr);});
  table.append(thead,tbody);output.append(table);
  status.textContent=data.row_count+" row(s) · "+data.duration_ms+" ms"+(data.truncated?" · first 100 rows shown":"");
 }catch(error){const message=document.createElement("p");message.className="academy-sql-error";message.textContent=error.message;output.append(message);status.textContent="Query not completed.";}
 finally{button.disabled=false;}
}

function runStudentPreview(){
 const htmlCode=$("academy-editor-html").value, cssCode=$("academy-editor-css").value, jsCode=$("academy-editor-js").value;
 const doc='<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; connect-src \'none\'; form-action \'none\'; object-src \'none\'; base-uri \'none\'; frame-src \'none\'; script-src \'unsafe-inline\'; style-src \'unsafe-inline\'; img-src data: blob:; font-src data:;"><style>'+cssCode.replace(/<\/style/gi,'<\\/style')+'</style></head><body>'+htmlCode+'<script>'+jsCode.replace(/<\/script/gi,'<\\/script')+'<\\/script></body></html>';
 const frame=$("academy-code-preview");
 frame.srcdoc=doc;
 $("academy-run-status").textContent="Preview updated in a restricted frame.";
 const saved=JSON.parse(localStorage.getItem(draftKey)||"{}");
 saved[activeCourse]={html:htmlCode,css:cssCode,js:jsCode};
 localStorage.setItem(draftKey,JSON.stringify(saved));
}

function revealLessonPanel(){
 if(window.matchMedia&&window.matchMedia("(max-width:1040px)").matches){const panel=$("academy-lesson");if(panel)panel.scrollIntoView({block:"start"});}
}
function goLesson(title){
 if(!title)return;
 activeLesson=title;saveLocation();courseView();revealLessonPanel();
}
async function copyCodeExample(){
 const button=$("academy-copy-example"),text=$("academy-lesson-code").textContent;
 try{
  if(window.GoksClipboard?.copy){const copied=await window.GoksClipboard.copy(text);if(!copied)throw new Error("copy failed");}
  else await navigator.clipboard.writeText(text);
  button.textContent="Copied ✓";
 }catch(_){button.textContent="Copy unavailable";}
 setTimeout(()=>{button.textContent="Copy example";},1800);
}
function saveProjectField(target){
 const saved=JSON.parse(localStorage.getItem(draftKey)||"{}");
 if(target.matches("[data-project]"))saved["project:"+activeCourse+":"+target.dataset.project]=target.checked;
 else if(target.matches("[data-rubric]")){const parts=target.dataset.rubric.split(":");saved["rubric:"+activeCourse+":"+parts[0]+":"+parts[1]]=target.checked;}
 else saved["evidence:"+activeCourse+":"+target.dataset.evidence]=target.value;
 localStorage.setItem(draftKey,JSON.stringify(saved));
}
function init(){
 if(!$("academy"))return;
 if(!restoreLocation())activeLesson=courses[0].modules[0].lessons[0].title;
 $("academy-search").addEventListener("input",e=>{searchTerm=e.target.value;list();});
 $("academy-course-list").addEventListener("click",e=>{const b=e.target.closest("[data-course]");if(b)setCourse(b.dataset.course);});
 $("academy-modules").addEventListener("click",e=>{const b=e.target.closest("[data-lesson]");if(b)goLesson(b.dataset.lesson);});
 $("academy-prev-lesson").addEventListener("click",e=>goLesson(e.currentTarget.dataset.lesson));
 $("academy-next-lesson").addEventListener("click",e=>goLesson(e.currentTarget.dataset.lesson));
 $("academy-mark-done").addEventListener("click",()=>{const e=find(activeCourse,activeLesson);if(!e)return;const k=key(e.course,e.lesson);if(progress[k])delete progress[k];else progress[k]=true;save();render(true);});
 $("academy-download-notes").addEventListener("click",download);
 $("academy-download-pack").addEventListener("click",downloadCoursePack);
 $("academy-download-formulas").addEventListener("click",downloadFormulaSheet);
 $("academy-copy-example").addEventListener("click",copyCodeExample);
 document.querySelectorAll(".academy-materials-menu button").forEach(btn=>btn.addEventListener("click",()=>{const details=btn.closest(".academy-materials");if(details)details.open=false;}));
 $("academy-run-code").addEventListener("click",runStudentPreview);
 $("academy-run-sql").addEventListener("click",runSqlPractice);
 $("academy-run-python").addEventListener("click",runPythonPractice);
 $("academy-check-python").addEventListener("click",refreshPythonStatus);
 $("academy-copy-build").addEventListener("click",async()=>{try{await navigator.clipboard.writeText("docker build -f Dockerfile.academy-python -t workspacegoks-academy-python:3.12 .");$("academy-python-status").textContent="Build command copied.";}catch(_){$("academy-python-status").textContent="Copy is unavailable. Select and copy the command shown above.";}});
 $("academy-reset-python").addEventListener("click",()=>{const saved=JSON.parse(localStorage.getItem(draftKey)||"{}");delete saved["python:"+activeCourse];localStorage.setItem(draftKey,JSON.stringify(saved));const entry=find(activeCourse,activeLesson);if(entry)renderActivities(entry);$("academy-python-output").textContent="";});
 $("academy-reset-sql").addEventListener("click",()=>{$("academy-sql-editor").value="SELECT employee_name, department, city FROM employees ORDER BY employee_name;";$("academy-sql-results").replaceChildren();$("academy-sql-status").textContent="Example restored. Run it to see the result.";});
 $("academy-reset-code").addEventListener("click",()=>{ $("academy-editor-html").value=starter.html;$("academy-editor-css").value=starter.css;$("academy-editor-js").value=starter.js;runStudentPreview();});
 $("academy-quiz").addEventListener("click",e=>{
  if(e.target.id!=="academy-check-quiz")return;
  const qs=quizBank[activeCourse]||[], explanations=quizExplanations[activeCourse]||[];
  let score=0;
  const feedback=qs.map((q,i)=>{
   const selected=document.querySelector("input[name=academy-q-"+i+"]:checked");
   const correct=!!selected&&Number(selected.value)===q[4];
   if(correct)score++;
   const answer=[q[1],q[2],q[3]].filter(Boolean)[q[4]];
   const item=document.createElement("li"); item.className=correct?"is-correct":"is-incorrect";
   const heading=document.createElement("strong"); heading.textContent=(correct?"Correct · ":"Review · ")+q[0];
   const detail=document.createElement("span"); detail.textContent=explanations[i]||("Correct answer: "+answer);
   item.append(heading,detail); return item;
  });
  const scores=JSON.parse(localStorage.getItem(quizScoreKey)||"{}"), previous=scores[activeCourse];
  scores[activeCourse]={latest:score,total:qs.length,best:Math.max(score,previous?.best||0)};
  localStorage.setItem(quizScoreKey,JSON.stringify(scores));
  $("academy-quiz-result").textContent="Score: "+score+" of "+qs.length+". Best: "+scores[activeCourse].best+" of "+qs.length+".";
  let panel=$("academy-quiz-feedback");
  if(!panel){panel=document.createElement("ol");panel.id="academy-quiz-feedback";panel.className="academy-quiz-feedback";$("academy-quiz").append(panel);}
  panel.replaceChildren(...feedback);
 });
 $("academy-projects").addEventListener("change",e=>{if(!e.target.matches("[data-project],[data-rubric],[data-evidence]"))return;saveProjectField(e.target);});
 $("academy-projects").addEventListener("input",e=>{if(e.target.matches("[data-evidence]"))saveProjectField(e.target);});
 initPythonPanel();
 render();
}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init,{once:true});else init();
})();