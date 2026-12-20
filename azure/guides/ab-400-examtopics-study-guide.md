# AB-400 Extending Microsoft Power Platform Solutions with Code and AI Study Guide

_11 questions generated from ExamTopics discussions._

**Official Exam & Registration:** [Register for AB-400 on Microsoft Learn](https://learn.microsoft.com/en-us/credentials/certifications/power-platform-developer-associate/?practice-assessment-type=certification)

## Table of contents

- [Q2.1](#q2-1)
- [Q2.2](#q2-2)
- [Q2.3](#q2-3)
- [Q2.4](#q2-4)
- [Q2.5](#q2-5)
- [Q2.6](#q2-6)
- [Q2.7](#q2-7)
- [Q2.8](#q2-8)
- [Q2.9](#q2-9)
- [Q2.10](#q2-10)
- [Q2.14](#q2-14)

<a id="q2-1"></a>
## Q2.1 (ID 1024613)

You must move an API key between environments by using a solution. You must use an environment variable with a data type of Secret.
You need to create the environment variable.
What must you create first?

✅ **A.** Azure Key Vault
⭕ **B.** Certificate
⭕ **C.** Client secret
⭕ **D.** Application user

**Correct answer:** A
**Most voted:** A

<a id="q2-2"></a>
## Q2.2 (ID 1024614)

DRAG DROP
You are the lead Microsoft Power Platform developer for a company.
Your team of developers is unable to work on the same components at the same time.
The developers have the following requirements:
A mechanism to automatically push individual changes they make into the existing environments for testing.
A dedicated environment for all development work.
The ability to run, but not create, deployments from directly within Microsoft Power Platform.
You need to implement a process to manage the development activities.
Which four steps should you perform in sequence? To answer, move the appropriate steps from the list of steps to manage development activities to the answer area and arrange them in the correct order.

**Exhibits**
- Exhibit 1: ![Exhibit 1](../assets/exhibits/ab-400/1024614_0.png)

_DRAG DROP — the original ExamTopics question expects you to drag and drop items; the correct targets are not published._

**Most voted:** Official ExamTopics answer key (see exhibit below)

**Answer exhibits**
- Answer Exhibit 1: ![Official answer key exhibit](../assets/exhibits/ab-400/1024614_ans_0.png)

<a id="q2-3"></a>
## Q2.3 (ID 1024615)

DRAG DROP
You have a Microsoft Power Platform solution that includes canvas apps and Power Automate cloud flows. The canvas apps and flows interact with a third-party content management system (CMS). You store the URL for the CMS version (development or production) in an environment variable.
You deploy the solution to a production environment. You observe that the environment variable references the development URL for the CMS. You update the URL value of the variable directly in the production environment.
You need to assess which environment variable value will be used in the following scenarios.
Which versions of the environment variable will the solution use? To answer, drag the appropriate environment variable versions to the correct scenarios. Each environment variable version may be used once, more than once, or not at all. You may need to drag the split bar between panes or scroll to view content.
NOTE: Each correct selection is worth one point.

**Exhibits**
- Exhibit 1: ![Exhibit 1](../assets/exhibits/ab-400/1024615_0.png)

_DRAG DROP — the original ExamTopics question expects you to drag and drop items; the correct targets are not published._

**Most voted:** Official ExamTopics answer key (see exhibit below)

**Answer exhibits**
- Answer Exhibit 1: ![Official answer key exhibit](../assets/exhibits/ab-400/1024615_ans_0.png)

<a id="q2-4"></a>
## Q2.4 (ID 1024616)

A company deploys managed customizations by using two solutions, SolutionA and SolutionB. The solutions share components with one another.
A developer for SolutionA requires a new development environment. Customizations made in SolutionA must not interfere with customizations made in SolutionB.
You need to import solutions to prepare the environment.
What should you do?

✅ **A.** Import SolutionA as unmanaged and SolutionB as managed.
⭕ **B.** Import SolutionA and SolutionB as unmanaged.
⭕ **C.** Import SolutionA and SolutionB as managed.
⭕ **D.** Import SolutionA as managed and SolutionB as unmanaged.

**Correct answer:** A
**Most voted:** A

<a id="q2-5"></a>
## Q2.5 (ID 1024617)

A company uses a Power Apps code app to submit expense approvals.
Business analysts at the company frequently update approval routing rules, escalation criteria, and approver selection requirements.
The business analysts require a solution that:
Triggers a reusable approval process.
Allows business analysts to maintain approval logic.
Minimizes application code changes.
You need to recommend an implementation approach.
Which three actions should you recommend? Each correct answer presents part of the solution.
NOTE: Each correct selection is worth one point.

✅ **A.** Import the generated service class.
⭕ **B.** Add a Dataverse custom action to the code app.
⭕ **C.** Add environment variables to the code app.
⭕ **D.** Edit power.config.json.
✅ **E.** Execute the approval flow with the Run method.
✅ **F.** Add a Power Automate cloud flow to the code app.

**Correct answer:** A, E, F
**Most voted:** AEF

<a id="q2-6"></a>
## Q2.6 (ID 1024618)

A company plans to develop a Power Apps code app that retrieves user profile information from Microsoft 365.
The target environment contains a canvas app that performs the same actions.
The company requires a solution that:
Uses existing configurations.
Generates the connector service artifacts required by the code app.
Avoids implementing custom authentication logic.
You need to configure the code app to call the connector.
Which two actions should you perform? Each correct answer presents part of the solution.
NOTE: Each correct selection is worth one point.

⭕ **A.** Generate a custom connector that wraps the Office 365 Users API.
✅ **B.** Add the Office 365 Users connector as a data source.
⭕ **C.** Create a separate connector connection for each user at runtime.
⭕ **D.** Add the Microsoft Entra ID Protection connector as a data source.
✅ **E.** Use an existing connector connection when configuring the data source.
⭕ **F.** Configure a Power Automate cloud flow to retrieve user profiles.

**Correct answer:** B, E
**Most voted:** BE

<a id="q2-7"></a>
## Q2.7 (ID 1024619)

DRAG DROP
A company requires a Power Apps code app that retrieves operational information by using a Microsoft Power Platform connector.
The implementation must:
Use the supported connector configuration process.
Consume the connection through the generated code app service layer.
You need to configure the code app to use the connector.
Which four actions should you perform in sequence? To answer, move the appropriate actions from the list of actions to the answer area and arrange them in the correct order.

**Exhibits**
- Exhibit 1: ![Exhibit 1](../assets/exhibits/ab-400/1024619_0.png)

_DRAG DROP — the original ExamTopics question expects you to drag and drop items; the correct targets are not published._

**Most voted:** Official ExamTopics answer key (see exhibit below)

**Answer exhibits**
- Answer Exhibit 1: ![Official answer key exhibit](../assets/exhibits/ab-400/1024619_ans_0.png)

<a id="q2-8"></a>
## Q2.8 (ID 1024620)

DRAG DROP
A company requires a Power Apps code app to retrieve Dataverse contact table metadata during application startup.
The code app must be able to determine the data type for the firstname and lastname columns.
The app must retrieve the least amount of data possible to keep performance high.
You need to modify the implementation by using Microsoft best practices.
Which three code blocks should you use to develop the solution? To answer, move the appropriate code blocks from the list of code blocks to the answer area and arrange them in the correct order.

**Exhibits**
- Exhibit 1: ![Exhibit 1](../assets/exhibits/ab-400/1024620_0.png)

_DRAG DROP — the original ExamTopics question expects you to drag and drop items; the correct targets are not published._

**Most voted:** Official ExamTopics answer key (see exhibit below)

**Answer exhibits**
- Answer Exhibit 1: ![Official answer key exhibit](../assets/exhibits/ab-400/1024620_ans_0.png)

<a id="q2-9"></a>
## Q2.9 (ID 436659)

A company plans to develop a Power Apps code app that uses the Dataverse Account table.
The code app must create a new Account record.
You need to use the appropriate generated service method.
Which method should you use?

⭕ **A.** AccountsService.create(newAccount as Omit);
✅ **B.** AccountsService.create(newAccount as Omit)
⭕ **C.** AccountsService.upload(newAccount)
⭕ **D.** AccountsService.create(newAccount)

**Correct answer:** B
**Most voted:** B

### Top explanations
- **EnriqueAprende** (1 upvotes [Most Recent, Selected Answer: B]): It´s B

<a id="q2-10"></a>
## Q2.10 (ID 1024622)

DRAG DROP
A development team maintains a Power Apps code app in development, test, and production environments. The code app has multiple data sources that differ based on the environment.
The team must deploy updates by using a repeatable ALM process. The team requires a solution that satisfies the following requirements:
Use the same app package across multiple environments.
Change data source connections without rebuilding the app.
You need to implement the solution.
Which action should you perform for each requirement? To answer, move the appropriate actions to the correct requirements. You may use each action once, more than once, or not at all. You may need to move the split bar between panes or scroll to view content.
NOTE: Each correct selection is worth one point.

**Exhibits**
- Exhibit 1: ![Exhibit 1](../assets/exhibits/ab-400/1024622_0.png)

_DRAG DROP — the original ExamTopics question expects you to drag and drop items; the correct targets are not published._

**Most voted:** Official ExamTopics answer key (see exhibit below)

**Answer exhibits**
- Answer Exhibit 1: ![Official answer key exhibit](../assets/exhibits/ab-400/1024622_ans_0.png)

<a id="q2-14"></a>
## Q2.14 (ID 436682)

HOTSPOT
You have the following code registered on the OnChange event of the parentcustomerid column on a contact table form. The parentcustomerid field is a lookup which can be an account or a contact record.
Line numbering is provided for information only.
For each of the following statements, select Yes if the statement is true. Otherwise, select No.
NOTE: Each correct selection is worth one point.

**Exhibits**
- Exhibit 1: ![Exhibit 1](../assets/exhibits/ab-400/436682_0.png)
- Exhibit 2: ![Exhibit 2](../assets/exhibits/ab-400/436682_1.png)

_HOTSPOT — the original ExamTopics question expects you to mark areas on the exhibit above; the correct hotspot coordinates are not published._

**Most voted:** Not provided

### Top explanations
- **ElAprobador94** (1 upvotes [Most Recent]): I'm doubting the first question. Wouldn't Telephone1 end up having the value of 'null' after the else is executed? So the first question should be 'YES', because if parent is equal to 'null' then it runs the else and sets Telephone1 to 'null'.
