/**
 * Chapters 1 to 3.
 */
const L = require('./lib.cjs')
const { run, p, chapter, h2, h3, bullet, numbered, figure, table } = L

/* ================================================================== *
 * CHAPTER 1 - INTRODUCTION
 * ================================================================== */

function chapter1() {
  return [
    ...chapter(1, 'Introduction'),

    h2('1.1', 'Background'),
    p(
      'Most of us have bought a shirt online in our usual size and found, when it arrived, that it did not fit. Sometimes the chest was fine and the shoulders were too narrow. Sometimes the shirt fitted everywhere except the sleeves. The reason is simple: a size label is not a measurement. "M" is whatever the brand decided "M" should mean, and two brands rarely decide the same thing. A medium from one label can be a full size away from a medium from another.',
    ),
    p(
      'This has a real cost. Coresight Research estimated that online apparel returns in the United States cost retailers tens of billions of dollars in 2023, and industry surveys repeatedly name size and fit as the leading reason clothes come back [1]. The exact figures vary with how the studies are done, but the direction does not: fit is the single biggest problem in buying clothes without trying them on.',
    ),
    p(
      'The usual tool for choosing a size is the size chart. A size chart is a lookup table. It maps one or two body numbers, usually chest and waist, to a letter, and in doing so it throws away everything else about the body. Two people with the same chest can have shoulders four centimetres apart, and the narrower one will find the recommended shirt hanging off their shoulders. The chart cannot know this because it was never told.',
    ),
    p(
      'Large retailers have tried to improve on charts with size recommenders that learn from purchase and return history [2], [3]. These work well when there is plenty of history, but they learn the habits of similar customers, not the geometry of the garment. They cannot explain why a size will fit, and they struggle with a new brand or an unusual body. A separate line of research estimates body measurements from photographs [5]-[7], and another produces realistic try-on images [11], [12]. Measurement alone does not say whether a particular shirt will fit, and a try-on image shows how a garment looks without saying whether it is the right size.',
    ),
    p(
      'This project, the AI Powered Universal Garment Fit Intelligence Platform, takes a different route. It treats fit as a geometric question: how much room does this garment leave around this body, at each part of the body, and is that the right amount of room for this kind of garment? The body and the garment are both described as a stack of horizontal cross-sections, the difference between them is measured, and every recommendation is explained using the arithmetic that produced it. The artificial intelligence in the platform is the pair of neural network models, for pose estimation and person segmentation, that read the body from ordinary photographs; everything after that is deliberately explainable geometry. Internally, and in the rest of this report, we refer to the system as Project Vitruvian, after Leonardo da Vinci’s Vitruvian Man, a drawing about the proportions of the human body.',
    ),

    h2('1.2', 'Motivations'),
    p(
      'The project started from a personal annoyance. All three of us have returned clothes bought online, and in every case the problem was something a measurement could have caught. We wanted to build something that answers the question a shopper actually asks, which is not "what is my size?" but "will this particular shirt fit me, and if not, which one will?"',
    ),
    p('Four further motivations shaped the design:'),
    bullet([
      run('Explanation over prediction. ', { bold: true }),
      run(
        'A recommendation that says "L" and nothing else asks the shopper to trust it blindly. We wanted every answer to come with its reasons, for example "the chest has 16 cm of room against a target of 14 to 22 cm, but the shoulder of size M is 3 cm too narrow".',
      ),
    ]),
    bullet([
      run('Privacy. ', { bold: true }),
      run(
        'Body photographs are about as personal as data gets. Many measurement apps upload them to a server. We wanted the photographs to be processed on the user’s own device and never sent anywhere.',
      ),
    ]),
    bullet([
      run('Brands disagree about sizes. ', { bold: true }),
      run(
        'Indian shoppers buy from a wide mix of domestic and international labels, each with its own idea of what a size means. A system that compares measurements rather than labels can translate between them.',
      ),
    ]),
    bullet([
      run('Honesty about uncertainty. ', { bold: true }),
      run(
        'It is easy to make a prototype look more accurate than it is. We decided early that the system would never show an accuracy figure it had not earned, and would say plainly when it could not measure something.',
      ),
    ]),

    h2('1.3', 'Scope of the Project'),
    p(
      'The project delivers a working web application with a Python backend and a browser frontend. Its scope is set out in Table 1.1.',
    ),
    ...table(
      '1.1',
      'Scope of the project',
      ['In scope', 'Out of scope'],
      [
        ['Adult men’s and women’s bodies, with separate proportion models for each', 'Children and other body models'],
        ['Upper-body garments: formal shirts, casual shirts and T-shirts', 'Dresses, jackets, outerwear and footwear'],
        ['Lower-body garments: trousers, chinos, jeans, shorts and joggers', 'Cloth physics simulation (drape, gravity, collision)'],
        ['Body measurement from a front and a side photograph, processed in the browser', 'Photorealistic or AI-generated try-on images'],
        ['Manual entry and correction of every measurement', 'User accounts, login and saved profiles'],
        ['A demonstration catalogue of three fictional brands and 72 products', 'Real brand data (no real company’s sizing is used)'],
        ['Fit analysis, size recommendation, size comparison, cross-brand translation and two-garment comparison', 'A validation study against tape measurements (planned as future work)'],
        ['A 3D cross-section body with a fit heatmap', 'Mobile app packaging and public deployment'],
      ],
      [0.5, 0.5],
    ),
    p(
      'A note on the catalogue is worth making here, because it comes up again later. All garment data in the catalogue is constructed for demonstration and labelled as such. We deliberately did not attach invented measurements to real brand names, because that would misrepresent those companies’ sizing. The system is built so that real data, either measured by tape or transcribed from a published size chart, can be added with its source recorded.',
    ),
  ]
}

/* ================================================================== *
 * CHAPTER 2 - PROJECT DESCRIPTION AND GOALS
 * ================================================================== */

function chapter2() {
  return [
    ...chapter(2, 'Project Description and Goals'),

    h2('2.1', 'Literature Review'),
    p(
      'We reviewed work in five areas that touch the problem: size recommendation, body measurement from images, pose estimation and body models, virtual try-on, and the theory of garment ease. This section summarises what each area offers and where it stops short of the question we wanted to answer.',
    ),

    h3('2.1.1', 'Size Recommendation from Purchase Behaviour'),
    p(
      'Sembium et al. [2] describe the approach behind many large e-commerce size recommenders. Each customer and each product is given a hidden "true size" learned from purchase and return records, and a prediction of small, fit or large comes from the difference between the two. Misra, Wan and McAuley [3] extend this idea by learning fit semantics in a metric space from customer feedback. Both methods scale well and need no body measurements at all. Their weakness, for our purposes, is that they learn from history. A new brand, a new style or a customer with no purchase record gives them little to work with, and the learned sizes cannot be turned into a statement such as "the shoulders will be too wide".',
    ),

    h3('2.1.2', 'Body Measurement from Images'),
    p(
      'Estimating body measurements from images is an active research area. Gonzalez Tejeda and Mayer [5] train a convolutional network on synthetic renders of 3D body meshes and report small errors on that data. Škorvánková, Riečický and Madaras [6] estimate anthropometric measurements from silhouettes and point clouds, again with small errors on synthetic data. These results are impressive, but most are obtained on rendered images where the ground truth is exact by construction, the lighting is controlled and nobody is wearing a loose T-shirt.',
    ),
    p(
      'Sekar [7] studies what happens under weaker conditions, using a single camera with only rough calibration. The study finds that stronger calibration gives more stable circumference estimates, that adding learned pose-based regression did not reliably beat a simple scale-based baseline, and that loose clothing inflates the silhouette and causes waist estimates to come out too large. These findings matched our own experience closely and directly influenced our capture guidance.',
    ),

    h3('2.1.3', 'Pose Estimation and Parametric Body Models'),
    p(
      'BlazePose [8] is a lightweight pose model that finds 33 body landmarks in real time on a phone. It is available through Google’s MediaPipe framework [9], which can run in a web browser as WebAssembly. We use it for landmark detection, together with MediaPipe’s person segmentation model for the silhouette.',
    ),
    p(
      'Parametric body models such as SMPL [10] represent a body as a point in a learned shape space and can be fitted to images. We investigated SMPL-X as the core body representation and decided against it. A fitted SMPL body produces the circumferences that its learned shape space allows, not the ones that were measured, and the mapping from shape coefficients to a chest girth is hidden inside the model. For a system whose main promise is explanation, that is a step backwards. SMPL’s licence, which restricts commercial use and redistribution, was a secondary concern.',
    ),

    h3('2.1.4', 'Virtual Try-On'),
    p(
      'Image-based virtual try-on has improved rapidly. VITON-HD [11] produces high-resolution try-on images, and TryOnDiffusion [12] uses diffusion models to transfer a garment onto a person while keeping fine detail. These systems answer the question "what will this look like?" very well, but most of them ignore size altogether: they draw the garment to fit whoever is in the photograph. Kuribayashi, Nakai and Funabiki [13] are an exception. They resize the clothing region of a segmentation map using the real sizes of the person and the garment. Jain et al. [14] survey try-on systems and body-dimension estimation together and note that systems linking the two remain uncommon.',
    ),

    h3('2.1.5', 'Garment Ease and Interpretable Fit'),
    p(
      'Ease is the difference between a garment measurement and the body measurement it covers. Pattern makers have always worked in terms of ease, and the sizing literature, for example the collection edited by Ashdown [15], treats it as the basic unit of fit. ISO 8559-1 [16] defines exactly where each body measurement should be taken, which we used as a reference for our own measurement definitions.',
    ),
    p(
      'The closest academic work to ours is the interpretable fit evaluation framework of Zhang et al. [4]. It compares the actual ease of a garment at the bust, waist, shoulder and other points with a style-specific ideal ease, weights the deviations by body segment and combines them into a fit score with tight or loose feedback for each section. It was tested on 270 women trying on two jackets. Their framework shares our basic idea. It differs in that it starts from measured bodies rather than photographs and does not provide a visual model of the body.',
    ),
    p('Table 2.1 summarises the reviewed approaches.'),
    ...table(
      '2.1',
      'Summary of the reviewed literature',
      ['Work', 'Input', 'What it produces', 'Gap relevant to this project'],
      [
        ['Sembium et al. [2];\nMisra et al. [3]', 'Purchase and return history', 'Predicted size label', 'Needs history; cannot explain fit or handle new brands'],
        ['Gonzalez Tejeda and Mayer [5];\nŠkorvánková et al. [6]', 'Synthetic renders, silhouettes, point clouds', 'Body measurements', 'Stops at measurement; mostly evaluated on synthetic data'],
        ['Sekar [7]', 'Single camera, weak calibration', 'Measurements and an error study', 'Measurement only; shows the effect of clothing and calibration'],
        ['BlazePose / MediaPipe [8], [9]', 'One image or video', '33 landmarks, person mask', 'A building block, not a fit system'],
        ['SMPL [10]', 'Image or scan', 'Learned 3D body mesh', 'Girths come from the learned shape space, not from measurement'],
        ['VITON-HD [11];\nTryOnDiffusion [12]', 'Person image and garment image', 'Realistic try-on image', 'Appearance only; size is ignored'],
        ['Kuribayashi et al. [13]', 'Person image and real sizes', 'Size-adjusted try-on image', 'Resizes a 2D map; no reasoning about ease'],
        ['Zhang et al. [4]', 'Measured body and garment', 'Interpretable fit score', 'No photo capture and no 3D view'],
      ],
      [0.21, 0.2, 0.2, 0.39],
      { size: 20 },
    ),

    h2('2.2', 'Research Gap'),
    p(
      'Putting the literature together, we found that the pieces of a complete answer exist separately but are rarely connected. In particular:',
    ),
    bullet('Measurement research usually ends with a list of numbers. It does not go on to say whether a particular garment fits.'),
    bullet('Behavioural recommenders give a size but cannot explain it, and they depend on purchase history.'),
    bullet('Try-on systems show appearance, not fit, and most ignore the garment’s actual size.'),
    bullet('Interpretable fit frameworks exist, but they assume the body has already been measured and offer no visual explanation.'),
    bullet('Very few systems keep body photographs on the user’s device, and very few say clearly what they do not know.'),
    p(
      'The gap we address is therefore one of integration: a single representation of the body and the garment that is used for measurement, visualisation and scoring together, so that a shopper can go from two photographs to an explained, size-specific recommendation without the photographs ever leaving their device.',
    ),

    h2('2.3', 'Objectives'),
    p('The objectives of the project were:'),
    numbered('To estimate a person’s key body measurements from a front and a side photograph, entirely in the web browser, with a confidence value for each measurement and the option to correct any of them by hand.'),
    numbered('To represent the body and the garment in one common geometric model, built from anatomical cross-sections, so that the 3D view and the fit numbers come from the same objects.'),
    numbered('To score garment fit per dimension using ease targets that depend on the garment’s construction (woven or knit), the body type it is cut for and the wearer’s preferred fit (slim, regular or relaxed).'),
    numbered('To recommend the best size of a garment, explain why it won and why each other size lost, and translate that recommendation across brands.'),
    numbered('To let a user enter the measurements of a garment they already own and compare it with another garment, using the same engine.'),
    numbered('To show the result on an interactive 3D body with a heatmap whose colours follow the same rules as the score.'),
    numbered('To keep the system honest: record where every piece of data came from, refuse to measure what cannot be measured reliably and never report an accuracy figure that has not been measured.'),

    h2('2.4', 'Problem Statement'),
    p(
      'Given a person’s stated height, a front and a side photograph of them (or a set of typed measurements), their body type, their preferred fit and a garment available in several sizes, the problem is to determine which size of that garment fits the person best and to explain, dimension by dimension, why. The solution must work on an ordinary laptop or phone browser, must not transmit the photographs, must present the result visually on a model of the person’s body, and must make the reasoning and the reliability of its inputs visible to the user.',
    ),

    h2('2.5', 'Project Plan'),
    p(
      'We planned the work in phases, each ending with something that could be run and tested. The plan aimed at a working vertical slice for the first review on 9 September 2026, followed by refinement and expansion before the final submission. Figure 2.1 shows the schedule and Table 2.2 lists the main milestones as recorded in the project’s version history.',
    ),
    ...figure('2.1', 'fig2-1.jpg', 'Project schedule (completed work shaded, planned work hatched)', 420),
    ...table(
      '2.2',
      'Main project milestones',
      ['Date', 'Milestone'],
      [
        ['Aug 2026', 'Requirements discovery, literature review, architecture and technology selection'],
        ['7 Sep 2026', 'Project foundation; fit engine with traceable scoring; catalogue and API; measurement engine; cross-section body model; first 3D interface; browser capture with MediaPipe'],
        ['8 Sep 2026', 'Barcode lookup, demonstration bodies, size comparison, personal calibration, two-garment comparison, superelliptical surfaces and clearance field'],
        ['9 Sep 2026', 'Single geometry pipeline, garment shell and deformation, material model, validation framework; first review demonstration'],
        ['Sep to Oct 2026', 'Release 2: male and female bodies, catalogue rebuilt with Indian-familiar product names, heatmap tied to the fit bands, height rescaling, ideal garment measurements, onboarding flow, own-garment comparison, tie-break rule, accessibility and code splitting, end-to-end tests'],
        ['Oct 2026', 'Lower-body garments, mirror-ensemble pose estimation, separable legs, welcome screen'],
        ['Late Oct 2026', 'Research paper, project report and video presentation'],
        ['Planned', 'Validation study with real subjects and tape measurements'],
      ],
      [0.17, 0.83],
    ),
  ]
}

/* ================================================================== *
 * CHAPTER 3 - TECHNICAL SPECIFICATION
 * ================================================================== */

function chapter3() {
  return [
    ...chapter(3, 'Technical Specification'),

    h2('3.1', 'Requirements'),

    h3('3.1.1', 'Functional Requirements'),
    p(
      'Table 3.1 lists the functional requirements. Each one is implemented and covered by automated tests, except where noted in Chapter 7.',
    ),
    ...table(
      '3.1',
      'Functional requirements',
      ['ID', 'Requirement'],
      [
        ['FR1', 'Guide a new user through onboarding: name, body type (men’s or women’s proportions), height, garment type, preferred fit and optional photographs, followed by a review step.'],
        ['FR2', 'Detect body landmarks and a person mask from a front and a side photograph in the browser, and send only derived numbers to the server.'],
        ['FR3', 'Estimate chest or bust, waist and hip girths, shoulder width, sleeve length, torso length, upper-arm girth and leg measurements, each with a method and a confidence.'],
        ['FR4', 'Let the user edit or confirm every measurement, and label each one as estimated, user-confirmed or tape-measured.'],
        ['FR5', 'Rescale every photo-derived measurement when the height changes, while leaving typed values untouched.'],
        ['FR6', 'Show the ideal garment measurements for the chosen fit, derived from the same ease targets the recommendation uses.'],
        ['FR7', 'Let the user pick a garment from the catalogue, filtered to their body type, or look one up by barcode.'],
        ['FR8', 'Analyse every size of a garment, recommend the best one, give per-dimension reasons and explain why each other size lost.'],
        ['FR9', 'Apply a veto when a critical dimension (shoulder for tops, waistband for bottoms) fails, and break ties between equally scored sizes explicitly.'],
        ['FR10', 'Render a 3D body with the garment shell and a heatmap coloured by the same fit bands as the score.'],
        ['FR11', 'Analyse a garment whose measurements the user types in, without storing it.'],
        ['FR12', 'Compare two garments, each either from the catalogue or typed in, against the same body.'],
        ['FR13', 'Translate the user’s best size across every brand in the catalogue.'],
        ['FR14', 'Calibrate the girth model from one tape measurement, and summarise estimate-versus-tape observations for validation.'],
      ],
      [0.1, 0.9],
    ),

    h3('3.1.2', 'Non-Functional Requirements'),
    p(
      'Table 3.2 lists the qualities the system was built to and how each one is met. Each is checked either by an automated gate or by a test that runs against the finished page.',
    ),
    ...table(
      '3.2',
      'Non-functional requirements',
      ['Quality', 'Requirement and how it is met'],
      [
        ['Privacy', 'Photographs and the user’s name never leave the browser. The API has no field that can carry an image, and nothing is written to browser storage. Both are checked by end-to-end tests.'],
        ['Explainability', 'Every score is accompanied by a trace of body value, garment value, ease, target band, stretch relief and the reason for the target.'],
        ['Honesty', 'Every garment value carries its provenance. No accuracy figure appears anywhere, and a test checks the running page for one.'],
        ['Performance', 'A full fit analysis for a five-size garment completes in well under 100 ms on an ordinary laptop without a GPU (measured at 27.1 ms median).'],
        ['Portability', 'The same repository runs on Windows 11 and macOS on Apple Silicon. Computer vision runs in the browser, so no platform-specific Python packages are needed.'],
        ['Accessibility', 'Every colour token meets WCAG 2.1 AA contrast [17], checked by a script. The layout works down to a 360 px wide phone.'],
        ['Maintainability', 'The domain logic has no web or database imports. Strict type checking (mypy, TypeScript) and linting (ruff, oxlint) pass with no warnings.'],
        ['Reliability', 'Impossible input (negative, NaN or wildly out-of-range values) is rejected at the API boundary with a clear message instead of failing deep inside the geometry.'],
      ],
      [0.18, 0.82],
    ),

    h2('3.2', 'Feasibility Study'),

    h3('3.2.1', 'Technical Feasibility'),
    p(
      'The main technical risk was whether pose estimation and segmentation could run fast enough in a browser on a laptop with integrated graphics. MediaPipe Tasks Vision answered this. Its models load from the application’s own server in under a second and run as WebAssembly, using the GPU where one is available and the CPU otherwise. Everything after that is geometry and arithmetic that Python and NumPy handle in milliseconds. We confirmed early that the scientific Python packages we needed had stable binary wheels for both Windows and Apple Silicon on Python 3.11. Python 3.14 did not at the time, which is why the project is pinned to 3.11.',
    ),
    p(
      'A second risk was the 3D view. A full human mesh would need asset files and a rigging step. We avoided both by building the avatar directly from the measurement cross-sections, which three.js renders comfortably on integrated graphics.',
    ),

    h3('3.2.2', 'Economic Feasibility'),
    p(
      'The project uses only free and open-source software. No paid APIs, cloud services or licensed models were used. Development was done on two laptops the team already owned. The application runs locally and needs no server costs to demonstrate. A user needs nothing beyond a web browser and, optionally, a phone camera. Chapter 7 gives a cost breakdown.',
    ),

    h3('3.2.3', 'Social Feasibility'),
    p(
      'Better fit means fewer returns, and fewer returns mean less shipping, less packaging and fewer garments that end up discarded. For shoppers, the system replaces guesswork with a clear explanation. We were also careful about how the system talks about bodies. The choice between men’s and women’s proportions is presented as a choice of modelling assumptions, not a statement about the person. Values outside the typical range are flagged for the user to confirm, never rejected and never described as unusual. Keeping photographs on the device addresses the most obvious privacy concern a user would have.',
    ),

    h2('3.3', 'System Specification'),

    h3('3.3.1', 'Hardware Specification'),
    ...table(
      '3.3',
      'Hardware used and required',
      ['Item', 'Specification'],
      [
        ['Primary development laptop', 'ASUS Vivobook (K5504VA): Intel Core i9-13900H (14 cores, 20 threads), 16 GB LPDDR5 RAM, Intel Iris Xe integrated graphics, 256 GB NVMe SSD, Windows 11. No dedicated GPU.'],
        ['Secondary development laptop', 'Apple MacBook Air 13-inch: Apple M4 (10-core CPU, 10-core GPU), 16 GB unified memory, 512 GB SSD, macOS.'],
        ['Minimum for a user', 'Any recent laptop or smartphone with a modern browser that supports WebAssembly and WebGL. A camera is optional; photographs can be uploaded or measurements typed in.'],
        ['Server for the demonstration', 'The same laptop. The backend and the built frontend are served by one Python process on port 8000.'],
      ],
      [0.24, 0.76],
    ),

    h3('3.3.2', 'Software Specification'),
    ...table(
      '3.4',
      'Software stack',
      ['Layer', 'Technology and version', 'Purpose'],
      [
        ['Backend language', 'Python 3.11.9', 'Domain logic and API'],
        ['Web framework', 'FastAPI 0.141, Uvicorn 0.52', 'HTTP API (19 endpoints) and static file serving'],
        ['Validation', 'Pydantic 2.13, pydantic-settings 2.15', 'Request and response schemas, configuration'],
        ['Database', 'SQLite with SQLAlchemy 2.0', 'Garment catalogue (5 tables)'],
        ['Numerics', 'NumPy 2.4', 'Outline sampling and perimeters'],
        ['Frontend', 'React 19.2, TypeScript 6.0 (strict), Vite 8.2', 'User interface and build'],
        ['Styling and routing', 'Tailwind CSS 4.3, React Router 7.18', 'Layout, theming, onboarding routes'],
        ['State', 'Zustand 5.0, TanStack Query 5.102', 'In-memory profile and server data'],
        ['3D', 'three.js 0.185, React Three Fiber 9.7, drei 10.7', 'Body, garment shell and heatmap'],
        ['Computer vision', '@mediapipe/tasks-vision 1.0.1 (WebAssembly)', 'Pose landmarks and person segmentation'],
        ['Barcode', '@zxing/browser 0.2.1', 'Camera barcode scanning'],
        ['Testing', 'pytest 8.4, Vitest 5.0, Testing Library, Playwright 1.64', 'Unit, component and end-to-end tests'],
        ['Quality', 'ruff, mypy (strict), oxlint, tsc (strict)', 'Linting and type checking'],
        ['Runtime tools', 'Node.js 24, Git', 'Build scripts and version control'],
      ],
      [0.2, 0.42, 0.38],
    ),
  ]
}

module.exports = { chapter1, chapter2, chapter3 }
