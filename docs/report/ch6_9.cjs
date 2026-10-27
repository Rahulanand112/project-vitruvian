/**
 * Chapters 6 to 9 and Appendix A.
 */
const { AlignmentType, Paragraph } = require('docx')
const L = require('./lib.cjs')
const { run, p, chapter, h2, bullet, figure, table, code } = L

/* ================================================================== *
 * CHAPTER 6 - PROJECT DEMONSTRATION
 * ================================================================== */

function chapter6() {
  return [
    ...chapter(6, 'Project Demonstration'),
    p(
      'This chapter walks through the finished application as a user sees it. All screenshots were taken from the final build running locally, using the starting proportions for a 175 cm men’s body (chest 100 cm, waist 88 cm, hip 97 cm, shoulder 46 cm), which are the same as the "Reference" demonstration body.',
    ),

    h2('6.1', 'Running the Application'),
    p(
      'The project runs on Windows or macOS with Python 3.11 and Node.js installed. After a one-time setup, a single command serves the API and the built interface together:',
    ),
    ...code([
      'npm run setup      # first time only: virtual environment, dependencies, vision models',
      'py -3.11 start.py  # Windows (python3.11 start.py on macOS)',
      '                   # then open http://127.0.0.1:8000',
    ]),
    p(
      'For development, npm run dev starts the backend on port 8000 and the frontend on port 5173 with live reloading, and npm run check runs every linter, type checker and test suite.',
      { after: 200 },
    ),

    h2('6.2', 'Welcome and Onboarding'),
    p(
      'The first screen states what the application does in one sentence and makes three promises: it compares shapes rather than labels, the photographs never leave the device, and it says what it does not know (Figure 6.1). One button, "Measure me", starts the onboarding.',
    ),
    ...figure('6.1', 'fig6-1.jpg', 'Welcome screen', 420),
    p(
      'Onboarding asks one question per screen, with a progress bar and a breadcrumb trail. Figure 6.2 shows three of the steps: choosing the body proportions, choosing the type of garment and choosing the preferred fit. Each option carries a one-line explanation, for example that a knit "supplies its own give, so it is cut far closer". The photograph step is optional; a user who skips it starts from typical proportions for their height and can type in their own measurements later.',
    ),
    ...figure('6.2', 'fig6-2.jpg', 'Onboarding steps: body proportions, preferred fit (left) and garment type (right)', 430),
    p(
      'The last step summarises everything entered and lists every measurement with its source before anything is sent to the server (Figure 6.3). The text at the bottom reminds the user that the name and photographs stay in the browser.',
    ),
    ...figure('6.3', 'fig6-3.jpg', 'Review step at the end of onboarding', 300),

    h2('6.3', 'The Workspace'),
    p(
      'After onboarding the user arrives at the workspace (Figure 6.4). The top bar greets the user by name, shows the chosen body type, garment type and fit, and offers "Change garment" and "Edit profile" at the top right. The left column lists the catalogue, filtered to the user’s body type and garment type, grouped by brand. The right column holds the 3D body. Here the user has chosen the Indigo Lane Regular Fit Formal Shirt.',
    ),
    ...figure('6.4', 'fig6-4.jpg', 'Workspace with a garment selected', 430),

    h2('6.4', 'Fit Analysis and "Why This Size?"'),
    p(
      'Selecting a garment produces the fit analysis (Figure 6.5). The system recommends size L with a score of 96 and gives its reason in one line: six of eight dimensions are on target. Each dimension has a slider showing where the ease falls against the target band, coloured green inside the band and amber or red outside it. The shoulder is marked as critical. The confidence panel at the bottom shows 30% overall, with garment data at 0% because the catalogue is demonstration data, and the panel says exactly that.',
    ),
    p(
      'Below the dimensions, a section headed "Why not the other sizes" explains every rejected size. For this body, M and S are too tight at the shoulder (−3.1 cm and −6.8 cm against a target of 0 to 2.5 cm) and are vetoed, XXL is too loose at the shoulder, and XL’s sleeves are 6.5 cm longer than the target allows.',
    ),
    ...figure('6.5', 'fig6-5.jpg', 'Fit analysis panel for the selected shirt', 300),

    h2('6.5', 'The 3D Body and Heatmap'),
    p(
      'Figure 6.6 shows the 3D body with the garment shell drawn over it. The body is built from the measurement cross-sections and can be rotated and zoomed. The colours on the body follow the same bands as the score: the legend runs from "cannot be worn" through too tight, tight, good fit and loose to too loose. Through the chest, waist and hem the shirt is mostly in the good-fit colour, matching the panel.',
    ),
    p(
      'Near the shoulders the shell sits only about 0.3 cm off the body. The shoulder ring has no girth band of its own, so it takes its colour target from the nearest measured level, the chest, and is drawn in the tight colours. The shoulder dimension itself is inside its own band (+0.6 cm). We record this as a known limitation of the heatmap in Chapter 7.',
    ),
    ...figure('6.6', 'fig6-6.jpg', "3D body with garment shell and fit heatmap (men's body, size L)", 320),
    p(
      'Figure 6.7 shows the same workspace for a user who chose women’s proportions and a T-shirt. The labels change ("Bust" instead of "Chest"), the catalogue shows only women’s garments, and the body is built with the women’s levels and section shapes.',
    ),
    ...figure('6.7', 'fig6-7.jpg', "Workspace for a women's body with a Regular Fit Round-Neck T-Shirt", 430),

    h2('6.6', 'Comparing Sizes and Ideal Measurements'),
    p(
      'The size comparison table (Figure 6.8) puts every size of the garment side by side, with the effective ease of every dimension in every size and the final score at the bottom. It answers the question "why L and not XL?" at a glance: XL has more room everywhere, but its shoulder is 4.3 cm wider than the body and its sleeves 8.5 cm longer, both outside their bands, while L keeps the chest, waist, hem and shoulder inside theirs.',
    ),
    ...figure('6.8', 'fig6-8.png', 'Size comparison table', 420),
    p(
      'The ideal garment panel (Figure 6.9) works the other way round. Before the user picks anything, it lists what a garment of each type would have to measure, lying flat, to suit their body and their chosen fit. These are the figures a shopper can check against a published size chart. Changing the preferred fit to slim or relaxed moves these ranges without changing the body measurements.',
    ),
    ...figure('6.9', 'fig6-9.png', 'Ideal garment measurements for a regular fit', 370),

    h2('6.7', 'Measuring a Garment You Own'),
    p(
      'The "Measure one you own" tab lets the user type in the flat measurements of any garment and choose how stretchy it is (Figure 6.10). The note under the form states that nothing typed here is saved. The result (Figure 6.11) is a full fit analysis, labelled "User entered", with dimensions the user left blank listed as not assessed rather than guessed.',
    ),
    ...figure('6.10', 'fig6-10.png', 'Entering the measurements of a garment the user owns', 400),
    ...figure('6.11', 'fig6-11.jpg', 'Fit analysis of the typed-in garment', 320),

    h2('6.8', 'Comparing Two Garments and Brands'),
    p(
      'The comparison panel accepts two garments, each either picked from the catalogue or typed in. In Figure 6.12, garment A is the Mehra & Co. Regular Fit Formal Shirt and garment B is a shirt typed in by the user. Both are scored against the same body by the same engine. The system recommends M for A and L for B, shows their ease dimension by dimension, and concludes that the two fit about equally well, so the choice can rest on cut, colour or price. The last row shows that B’s data confidence is 40% because it was typed in.',
    ),
    ...figure('6.12', 'fig6-12.png', 'Comparing a catalogue shirt with a typed-in shirt', 400),
    p(
      'Finally, the cross-brand table (Figure 6.13) runs the engine over every product in the catalogue for the user’s body and lists the best size of each. The same body takes an M in some products and an L or XL in others, and a 32 or 34 in trousers, depending on how each brand cuts. The letters differ because the garments differ.',
    ),
    ...figure('6.13', 'fig6-13.jpg', 'Best size for the same body across brands (first rows)', 360),

    h2('6.9', 'Mobile Layout'),
    p(
      'The interface adapts to phone screens. Figure 6.14 shows the top of the workspace at 390 px, the width of a common phone. The end-to-end tests check that no page scrolls sideways at this width or at 360 px.',
    ),
    ...figure('6.14', 'fig6-14.png', 'Workspace on a 390 px wide phone screen', 155),
  ]
}

/* ================================================================== *
 * CHAPTER 7 - RESULT AND DISCUSSION
 * ================================================================== */

function chapter7() {
  return [
    ...chapter(7, 'Result and Discussion'),

    h2('7.1', 'Functional Results'),
    p(
      'The system meets each of the objectives set in Section 2.3. Table 7.1 summarises the status of each one.',
    ),
    ...table(
      '7.1',
      'Objectives and their status',
      ['Objective', 'Status', 'Evidence'],
      [
        ['1. Measurements from two photographs in the browser', 'Implemented', 'Capture module and measurement engine; round-trip tested on synthetic silhouettes to within 0.5%'],
        ['2. One geometric model for body and garment', 'Implemented', 'Single geometry pipeline; route-consistency and measurability tests'],
        ['3. Ease-based scoring by class, body type and fit', 'Implemented', 'Fit engine; body-type and intent tests'],
        ['4. Size recommendation with reasons; cross-brand', 'Implemented', 'Recommendation module; Chapter 6 demonstration'],
        ['5. Own-garment entry and comparison', 'Implemented', 'Inline-garment endpoint; 17 API tests'],
        ['6. 3D body with a heatmap tied to the score', 'Implemented, one known limitation', 'Heatmap agreement test; shoulder-ring colouring noted in Section 7.4'],
        ['7. Provenance, refusal and no unearned accuracy figure', 'Implemented', 'Provenance weights; neck exclusion; browser test for accuracy claims'],
      ],
      [0.35, 0.18, 0.47],
    ),
    p(
      'To check that recommendations respond to body shape rather than size alone, we ran the five demonstration bodies against the Regular Fit Formal Shirt of each brand, with a regular fit preference. The results are in Table 7.2.',
    ),
    ...table(
      '7.2',
      'Recommended size (and score) for the demonstration bodies, Regular Fit Formal Shirt',
      ['Body', 'Mehra & Co.', 'Indigo Lane', 'Tashan Clothing'],
      [
        ['Reference (175 cm, chest 100, shoulder 46)', 'M (95)', 'L (96)', 'M (94)'],
        ['Broad shoulders (chest 100, shoulder 48)', 'L (92)', 'XL (89)', 'M (93)'],
        ['Large chest, narrow waist (chest 112, waist 84)', 'XL (84)', 'XL (88)', 'L (88)'],
        ['Long torso (188 cm, same girths)', 'L (96)', 'L (92)', 'M (97)'],
        ['Smaller frame (165 cm, chest 90)', 'S (93)', 'M (97)', 'S (95)'],
      ],
      [0.4, 0.2, 0.2, 0.2],
    ),
    p(
      'Three things stand out. First, the broad-shouldered body has exactly the same chest as the reference body but is moved up a size in Mehra & Co. and Indigo Lane, because the shoulder constraint pushes it there. A chart keyed on chest alone could not do this. Second, the brands disagree as they were designed to: Indigo Lane, cut about a size narrow, consistently asks for a larger label than Mehra & Co. Third, Tashan Clothing does not move the broad-shouldered body up, because its fuller cut already leaves room at the shoulder. In every case the reason is visible in the dimension breakdown.',
    ),
    p(
      'Table 7.3 shows the effect of the fit preference on the reference body across the three cuts of the Mehra & Co. range. Choosing a relaxed fit moves the recommendation up a size for the slim and regular cuts, while the relaxed-cut shirt already has the room and stays at L for a relaxed preference.',
    ),
    ...table(
      '7.3',
      'Effect of fit preference on the reference body (Mehra & Co. shirts)',
      ['Preference', 'Slim Fit Formal', 'Regular Fit Formal', 'Relaxed Fit Linen-Blend'],
      [
        ['Slim', 'M (97, good)', 'M (98, good)', 'M (92, good)'],
        ['Regular', 'L (94, acceptable)', 'M (95, acceptable)', 'M (98, good)'],
        ['Relaxed', 'XL (83, acceptable)', 'L (91, acceptable)', 'L (98, good)'],
      ],
      [0.22, 0.26, 0.26, 0.26],
    ),
    p(
      'The verdict word and the score sometimes look out of step, for example a score of 95 with an "acceptable" verdict. This is the verdict cap at work: one dimension outside its band, such as a sleeve opening on the tight side, limits the verdict word even though the average stays high.',
    ),

    h2('7.2', 'Performance'),
    p(
      'Response times were measured by a benchmark script committed to the repository. It sends 30 requests in-process after a discarded warm-up and checks for an HTTP 200 response before timing anything. We added that check after discovering that an earlier informal measurement had been timing rejected requests. The measurements were taken on the primary development laptop (Intel Core i9-13900H, no dedicated GPU). Table 7.4 and Figure 7.1 show the results.',
    ),
    ...table(
      '7.4',
      'Endpoint latency in milliseconds (30 runs after warm-up)',
      ['Operation', 'Median', '95th percentile'],
      [
        ['Cross-section stack', '11.2', '13.7'],
        ['Body surface only', '19.6', '23.0'],
        ['Fit analysis, five sizes', '27.1', '32.8'],
        ['Body surface with garment and heatmap', '53.2', '62.6'],
        ['Cross-brand translation, whole catalogue (72 products)', '231.0', '352.3'],
      ],
      [0.56, 0.22, 0.22],
    ),
    ...figure('7.1', 'fig7-1.jpg', 'Endpoint latency on the development laptop', 420),
    p(
      'A full fit analysis takes under 30 ms, which is fast enough that the interface updates as the user edits a measurement. The cross-brand translation is the slowest operation because it analyses every size of every product; its time roughly doubled when the catalogue grew from 39 to 72 products, as expected for an exhaustive comparison. If the catalogue grew much larger, this is the first thing we would index. On the frontend, code splitting reduced the initial download from 532 kB to 217 kB (compressed). The 3D renderer, the vision models and the barcode reader load only when they are needed.',
    ),

    h2('7.3', 'Test Results'),
    p(
      'All 509 backend tests, 194 frontend tests and 22 end-to-end browser tests pass on the final code, and all four static analysis gates are clean (Section 5.2). The end-to-end tests confirm in a real browser that the user’s name never appears in any request, that no image is uploaded, that nothing is written to browser storage, that no accuracy figure appears on the page, and that the layout fits a 360 px phone.',
    ),

    h2('7.4', 'Discussion'),
    p('Several of the most useful lessons came from things that went wrong during development:'),
    bullet([
      run('The heatmap and the score disagreed. ', { bold: true }),
      run(
        'In the first release, a good-fitting T-shirt was painted as a warning because the heatmap used fixed distances while the score used garment-specific bands. Fixing this meant tying the heatmap to the engine’s own functions, and adding a test that checks agreement across the whole catalogue.',
      ),
    ]),
    bullet([
      run('Stretch made garments look bigger. ', { bold: true }),
      run(
        'Adding fabric stretch unconditionally inflated every knit garment. Treating stretch as relief, applied only when needed and only up to the band, fixed it.',
      ),
    ]),
    bullet([
      run('The neck could not be measured honestly. ', { bold: true }),
      run(
        'Instead of hiding a figure that was consistently 10 cm too large, we removed it and skip collar fit unless the user measures their neck.',
      ),
    ]),
    bullet([
      run('Two routes, two bodies. ', { bold: true }),
      run(
        'When the 3D route and the fit route built the body separately, they disagreed by 0.45 cm. One pipeline for both removed the problem for good.',
      ),
    ]),
    bullet([
      run('Ties were decided by accident. ', { bold: true }),
      run(
        'Neighbouring sizes often both scored 100, and the winner was whichever came first in the list. The tie-break rule made that decision deliberate and explainable.',
      ),
    ]),
    p('The project also has clear limitations, which we state plainly:'),
    bullet([
      run('No validation against real people. ', { bold: true }),
      run(
        'No measurement the system produces has yet been compared with a tape measurement on a real person, and no real photograph has been put through the full capture path. The system therefore reports no accuracy figure. This is the single largest gap, and more programming cannot close it.',
      ),
    ]),
    bullet([
      run('Synthetic catalogue. ', { bold: true }),
      run(
        'All 72 products are invented and marked as demonstration data, so garment-data confidence is 0%.',
      ),
    ]),
    bullet([
      run('Modelling constants are conventions. ', { bold: true }),
      run(
        'The level positions, depth ratios, shoulder correction and ease bands come from garment-drafting practice, not from survey data. The women’s constants are the least examined.',
      ),
    ]),
    bullet([
      run('Shoulder heatmap colour. ', { bold: true }),
      run(
        'The shoulder ring borrows its target from the chest band, so it can show tight colours when the shoulder dimension itself fits (Section 6.5).',
      ),
    ]),
    bullet([
      run('Legs are drawn as plain cylinders. ', { bold: true }),
      run(
        'Trousers receive a full verdict and dimension breakdown, but no trouser shell is rendered, so the heatmap covers the trunk only.',
      ),
    ]),
    bullet([
      run('Nothing is persisted. ', { bold: true }),
      run('Reloading the page starts again. This protects the user’s data but is a real inconvenience.'),
    ]),

    h2('7.5', 'Cost Analysis'),
    p('The project was built entirely with free and open-source tools, as shown in Table 7.5.'),
    ...table(
      '7.5',
      'Cost analysis',
      ['Item', 'Detail', 'Cost'],
      [
        ['Development hardware', 'Two laptops already owned by the team', '₹0 (no purchase)'],
        ['Programming languages and frameworks', 'Python, FastAPI, React, TypeScript, three.js (open source)', '₹0'],
        ['Computer vision models', 'MediaPipe Pose Landmarker and segmenter (free to use)', '₹0'],
        ['Database', 'SQLite (public domain)', '₹0'],
        ['Testing and quality tools', 'pytest, Vitest, Playwright, ruff, mypy, oxlint', '₹0'],
        ['Cloud services and paid APIs', 'None used; the application runs locally', '₹0'],
        ['Garment data', 'Constructed demonstration catalogue', '₹0'],
        ['Total', '', '₹0'],
      ],
      [0.33, 0.47, 0.2],
    ),
    p(
      'A public deployment would add hosting costs, but the server is light: one Python process with a small SQLite file, and all image processing happens on the user’s device. The main cost of taking the project further is not money but effort: recruiting volunteers and measuring them and their garments with a tape for the validation study.',
    ),
  ]
}

/* ================================================================== *
 * CHAPTER 8 - CONCLUSION
 * ================================================================== */

function chapter8() {
  return [
    ...chapter(8, 'Conclusion'),
    p(
      'We set out to answer a question every online shopper asks: will this garment actually fit me? Project Vitruvian answers it by comparing geometry instead of labels. The body is estimated from two photographs inside the browser, and the body and the garment are described with the same kind of cross-sections. Fit is measured as the room between them and judged against targets that depend on how the garment is made, which body it is cut for and how close the wearer likes it.',
    ),
    p('The main contributions of the project are:'),
    bullet([
      run('One geometry for everything. ', { bold: true }),
      run(
        'The measurement estimate, the 3D view and the fit score are three readings of the same object, so the picture cannot contradict the numbers. The measurability invariant guarantees that changing the shape of the model never changes a measurement.',
      ),
    ]),
    bullet([
      run('Explained recommendations. ', { bold: true }),
      run(
        'Every recommendation comes with a dimension-by-dimension trace, a reason for each rejected size, a shoulder or waistband veto and an explicit tie-break rule.',
      ),
    ]),
    bullet([
      run('Privacy by construction. ', { bold: true }),
      run(
        'The photographs and the user’s name never leave the browser, and the server has no field that could receive an image.',
      ),
    ]),
    bullet([
      run('Honest reporting. ', { bold: true }),
      run(
        'Every value carries its source, the system refuses to estimate what it cannot measure reliably, and it reports no accuracy figure because none has been earned.',
      ),
    ]),
    bullet([
      run('A complete, tested product. ', { bold: true }),
      run(
        'The system covers men’s and women’s bodies and upper- and lower-body garments, and offers onboarding, own-garment entry, size and garment comparison and cross-brand translation, backed by 725 automated tests.',
      ),
    ]),
    p(
      'The most important next step is a validation study: measure a group of volunteers with a tape, photograph them under varied conditions, and report the error at each measurement site with bias and spread kept separate. The system already contains the framework to do this and refuses to publish a figure until at least five observations exist for a site. Beyond that, we would like to add real garments to the catalogue (measured by tape or transcribed from published size charts with their sources), compare the heavier pose model with the one in use, draw a garment shell over the legs and fix the shoulder heatmap colouring.',
    ),
    p(
      'Working on this project taught us that the hardest part of a system like this is not writing the code but deciding what it should be willing to claim. A recommender that says "L" with confidence is easy to build. One that says "L, because these six dimensions fit and this one does not, and here is how much we trust each number" took far more care, and we think it is the more useful thing to have built.',
    ),
  ]
}

/* ================================================================== *
 * CHAPTER 9 - REFERENCES
 * ================================================================== */

const REFERENCES = [
  'Coresight Research, "The true cost of apparel returns: Alarming return rates require loss-minimization solutions," Coresight Research, New York, NY, USA, 2023. [Online]. Available: https://coresight.com/research/the-true-cost-of-apparel-returns-alarming-return-rates-require-loss-minimization-solutions',
  'V. Sembium, R. Rastogi, A. Saroop, and S. Merugu, "Recommending product sizes to customers," in Proc. 11th ACM Conf. Recommender Systems (RecSys ’17), Como, Italy, 2017.',
  'R. Misra, M. Wan, and J. McAuley, "Decomposing fit semantics for product size recommendation in metric spaces," in Proc. 12th ACM Conf. Recommender Systems (RecSys ’18), Vancouver, BC, Canada, 2018, doi: 10.1145/3240323.3240398.',
  'X. Zhang, J. Yang, H. He, H. Qu, and J. Luo, "An interpretable multi-dimensional fit evaluation framework for online apparel size recommendation," Textiles, vol. 6, no. 3, Art. no. 75, 2026, doi: 10.3390/textiles6030075.',
  'Y. Gonzalez Tejeda and H. A. Mayer, "A neural anthropometer learning from body dimensions computed on human 3D meshes," arXiv:2110.04064, 2021.',
  'D. Škorvánková, A. Riečický, and M. Madaras, "Automatic estimation of anthropometric human body measurements," in Proc. 17th Int. Joint Conf. Computer Vision, Imaging and Computer Graphics Theory and Applications (VISIGRAPP), 2022.',
  'G. Sekar, "An empirical study of monocular human body measurement under weak calibration," arXiv:2601.01639, 2026.',
  'V. Bazarevsky, I. Grishchenko, K. Raveendran, T. Zhu, F. Zhang, and M. Grundmann, "BlazePose: On-device real-time body pose tracking," arXiv:2006.10204, 2020.',
  'C. Lugaresi et al., "MediaPipe: A framework for building perception pipelines," arXiv:1906.08172, 2019.',
  'M. Loper, N. Mahmood, J. Romero, G. Pons-Moll, and M. J. Black, "SMPL: A skinned multi-person linear model," ACM Trans. Graphics, vol. 34, no. 6, pp. 1–16, 2015.',
  'S. Choi, S. Park, M. Lee, and J. Choo, "VITON-HD: High-resolution virtual try-on via misalignment-aware normalization," in Proc. IEEE/CVF Conf. Computer Vision and Pattern Recognition (CVPR), 2021, pp. 14131–14140.',
  'L. Zhu, D. Yang, T. Zhu, F. Reda, W. Chan, C. Saharia, M. Norouzi, and I. Kemelmacher-Shlizerman, "TryOnDiffusion: A tale of two UNets," in Proc. IEEE/CVF Conf. Computer Vision and Pattern Recognition (CVPR), 2023, pp. 4606–4615.',
  'M. Kuribayashi, K. Nakai, and N. Funabiki, "Image-based virtual try-on system with clothing-size adjustment," arXiv:2302.14197, 2023.',
  'R. Jain, A. Kumar, P. Chauhan, and A. Sood, "Anthropometrical virtual try-on: A survey on virtual try-ons and human body dimension estimation," in Proc. Int. Conf. Emerging Trends in Artificial Intelligence and Smart Systems (THEETAS 2022), Jabalpur, India, 2022, doi: 10.4108/eai.16-4-2022.2318169.',
  'S. P. Ashdown, Ed., Sizing in Clothing: Developing Effective Sizing Systems for Ready-to-Wear Clothing. Cambridge, U.K.: Woodhead Publishing, 2007.',
  'Size Designation of Clothes, Part 1: Anthropometric Definitions for Body Measurement, ISO 8559-1:2017, International Organization for Standardization, Geneva, Switzerland, 2017.',
  'World Wide Web Consortium, "Web Content Accessibility Guidelines (WCAG) 2.1," W3C Recommendation, 2018.',
  'S. Ramanujan, "Modular equations and approximations to π," Quarterly Journal of Pure and Applied Mathematics, vol. 45, pp. 350–372, 1914.',
  'C. Yuksel, S. Schaefer, and J. Keyser, "Parameterization and applications of Catmull–Rom curves," Computer-Aided Design, vol. 43, no. 7, pp. 747–755, 2011.',
  'A. H. Barr, "Superquadrics and angle-preserving transformations," IEEE Computer Graphics and Applications, vol. 1, no. 1, pp. 11–23, 1981.',
]

function chapter9() {
  return [
    ...chapter(9, 'References'),
    ...REFERENCES.map(
      (r, i) =>
        new Paragraph({
          alignment: AlignmentType.JUSTIFIED,
          spacing: { line: L.ONE_15, after: 140 },
          indent: { left: 620, hanging: 620 },
          children: [run('[' + (i + 1) + ']' + ' ' + r)],
        }),
    ),
  ]
}

/* ================================================================== *
 * APPENDIX A
 * ================================================================== */

const SAMPLES = [
  {
    title: 'A.1 Scoring a Dimension and Labelling It (backend/app/domain/fit/scoring.py)',
    note: 'The plateau scoring curve of Equation 5.8, and the classification derived from the same penalties so that the label and the score cannot disagree.',
    lines: [
      'def dimension_score(effective_ease_cm: float, band: EaseBand) -> float:',
      '    shortfall = max(0.0, band.ideal_min_cm - effective_ease_cm)',
      '    excess = max(0.0, effective_ease_cm - band.ideal_max_cm)',
      '    penalty = shortfall * band.penalty_per_cm_tight + excess * band.penalty_per_cm_loose',
      '    return max(0.0, min(100.0, 100.0 - penalty))',
      '',
      '',
      'def classify(effective_ease_cm: float, band: EaseBand) -> FitClassification:',
      '    if effective_ease_cm < band.ideal_min_cm:',
      '        shortfall = band.ideal_min_cm - effective_ease_cm',
      '        if shortfall * band.penalty_per_cm_tight > CLASSIFICATION_DROP:',
      '            return FitClassification.TOO_TIGHT',
      '        return FitClassification.TIGHT',
      '    if effective_ease_cm > band.ideal_max_cm:',
      '        excess = effective_ease_cm - band.ideal_max_cm',
      '        if excess * band.penalty_per_cm_loose > CLASSIFICATION_DROP:',
      '            return FitClassification.TOO_LOOSE',
      '        return FitClassification.LOOSE',
      '    return FitClassification.GOOD',
    ],
  },
  {
    title: 'A.2 Stretch as Relief, Not Inflation (backend/app/domain/fit/material.py)',
    note: 'Equations 5.5 and 5.6. Stretch is never applied to lengths or spans, and only up to the bottom of the band.',
    lines: [
      'def stretch_capability_cm(',
      '    body_value_cm: float,',
      '    fabric: Fabric,',
      '    comparison: ComparisonType,',
      ') -> float:',
      '    if comparison is not ComparisonType.CIRCUMFERENCE:',
      '        return 0.0',
      '    allowance = body_value_cm * fabric.effective_stretch',
      '    return min(allowance, MAX_STRETCH_ALLOWANCE_CM)',
      '',
      '',
      'def applied_stretch_cm(raw_ease_cm: float, ideal_min_cm: float, capability_cm: float) -> float:',
      '    if capability_cm <= 0.0:',
      '        return 0.0',
      '    shortfall = ideal_min_cm - raw_ease_cm',
      '    if shortfall <= 0.0:',
      '        return 0.0',
      '    return min(capability_cm, shortfall)',
    ],
  },
  {
    title: 'A.3 The Core of the Fit Engine (backend/app/domain/fit/engine.py, abridged)',
    note: 'Ease, stretch relief and the weighted mean, followed by the critical veto that stops the engine drifting towards the largest size.',
    lines: [
      'garment_equivalent = (',
      '    garment_measurement.value_cm * 2.0',
      '    if pairing.comparison is ComparisonType.CIRCUMFERENCE',
      '    else garment_measurement.value_cm',
      ')',
      'raw_ease = garment_equivalent - body_measurement.value_cm',
      'capability = stretch_capability_cm(',
      '    body_measurement.value_cm, garment.fabric, pairing.comparison',
      ')',
      'allowance = applied_stretch_cm(raw_ease, band.ideal_min_cm, capability)',
      'effective_ease = raw_ease + allowance',
      '# ... the full trace for this dimension is appended to results ...',
      '',
      'weighted_score = _weighted_mean(',
      '    values=[r.score for r in results], weights=[r.weight for r in results]',
      ')',
      'veto_dimension = _find_veto(results)',
      'if veto_dimension is not None:',
      '    final_score = min(weighted_score, CRITICAL_VETO_CEILING)',
      '    # ... the veto reason names the failing dimension ...',
      'else:',
      '    final_score = weighted_score',
      '',
      '',
      'def _find_veto(results: list[FitDimensionResult]) -> FitDimensionResult | None:',
      '    failing = [r for r in results if r.is_critical and r.score < CRITICAL_VETO_SCORE]',
      '    if not failing:',
      '        return None',
      '    return min(failing, key=lambda r: r.score)',
    ],
  },
  {
    title: 'A.4 The Tie-Break (backend/app/domain/fit/trace.py)',
    note: 'Equation 5.9: how far off-centre a size sits in its bands, weighted by importance.',
    lines: [
      'def band_offset(self) -> float:',
      '    total_weight = 0.0',
      '    total = 0.0',
      '    for dimension in self.dimensions:',
      '        half_width = (dimension.ideal_max_cm - dimension.ideal_min_cm) / 2.0',
      '        if half_width <= 0.0:',
      '            continue',
      '        midpoint = (dimension.ideal_min_cm + dimension.ideal_max_cm) / 2.0',
      '        offset = abs(dimension.effective_ease_cm - midpoint) / half_width',
      '        total += dimension.weight * min(1.0, offset)',
      '        total_weight += dimension.weight',
      '    return total / total_weight if total_weight > 0.0 else 1.0',
    ],
  },
  {
    title: 'A.5 The Measurability Invariant and the Ellipse Perimeter',
    note: 'The first function comes from the body model (surface.py) and the second from the measurement geometry module (geometry.py). Every outline is scaled until its perimeter equals the measured girth; Ramanujan’s approximation gives the perimeter of the elliptical capture model (Equation 5.2).',
    lines: [
      'def scale_outline_to_girth(',
      '    points: list[tuple[float, float]], girth_cm: float',
      ') -> list[tuple[float, float]]:',
      '    if girth_cm <= 0:',
      '        raise ValueError("girth must be positive")',
      '    current = polygon_perimeter(points)',
      '    if current <= 0:  # pragma: no cover - degenerate input',
      '        raise ValueError("cannot scale a degenerate outline")',
      '    factor = girth_cm / current',
      '    return [(x * factor, z * factor) for x, z in points]',
      '',
      '',
      'def ellipse_perimeter(semi_major: float, semi_minor: float) -> float:',
      '    if semi_major < 0 or semi_minor < 0:',
      '        raise ValueError("ellipse semi-axes must be non-negative")',
      '    if semi_major == 0 and semi_minor == 0:',
      '        return 0.0',
      '    a, b = semi_major, semi_minor',
      '    return math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b)))',
    ],
  },
  {
    title: 'A.6 Sub-Pixel Edges and Band Medians (frontend/src/features/capture/extract.ts)',
    note: 'The edge is placed where the segmentation probability crosses 0.5, and each profile sample is the median of its slice.',
    lines: [
      'function crossing(xInside: number, vInside: number, xOutside: number, vOutside: number): number {',
      '  const span = vInside - vOutside',
      '  if (!Number.isFinite(span) || Math.abs(span) < 1e-9) {',
      '    return (xInside + xOutside) / 2',
      '  }',
      '  const t = (vInside - FOREGROUND_THRESHOLD) / span',
      '  return xInside + Math.min(1, Math.max(0, t)) * (xOutside - xInside)',
      '}',
      '',
      'export function median(values: number[]): number {',
      '  if (values.length === 0) return 0',
      '  const sorted = [...values].sort((a, b) => a - b)',
      '  const middle = sorted.length >> 1',
      '  return sorted.length % 2 === 1',
      '    ? sorted[middle]!',
      '    : (sorted[middle - 1]! + sorted[middle]!) / 2',
      '}',
    ],
  },
]

function appendixA() {
  const out = [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 320, line: L.ONE_5 },
      pageBreakBefore: true,
      children: [run('APPENDIX A – SAMPLE CODE', { bold: true, size: 32 })],
    }),
    p(
      'This appendix reproduces short extracts from the project’s source code. They are copied from the final version of the repository; long explanatory comments have been removed to save space.',
    ),
  ]

  for (const sample of SAMPLES) {
    out.push(
      new Paragraph({
        spacing: { before: 300, after: 100, line: L.ONE_15 },
        children: [run(sample.title, { bold: true, size: 26 })],
      }),
      p(sample.note, { after: 160 }),
      ...code(sample.lines),
      new Paragraph({ spacing: { after: 200 }, children: [run('')] }),
    )
  }

  return out
}

module.exports = { chapter6, chapter7, chapter8, chapter9, appendixA }
