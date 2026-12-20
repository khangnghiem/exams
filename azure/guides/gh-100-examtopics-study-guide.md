# GH-100 GitHub Enterprise Administrator Study Guide

_12 questions generated from ExamTopics discussions._

**Official Exam & Registration:** [Register for GH-100 on Microsoft Learn](https://learn.microsoft.com/en-us/credentials/certifications/github-administration/?practice-assessment-type=certification)

## Table of contents

- [Q1.1](#q1-1)
- [Q1.2](#q1-2)
- [Q1.3](#q1-3)
- [Q1.4](#q1-4)
- [Q1.5](#q1-5)
- [Q1.6](#q1-6)
- [Q1.7](#q1-7)
- [Q1.8](#q1-8)
- [Q1.9](#q1-9)
- [Q1.10](#q1-10)
- [Q2.3](#q2-3)
- [Q3.4](#q3-4)

<a id="q1-1"></a>
## Q1.1 (ID 959289)

You have subscribed to GitHub Premium Support, and you need to submit a support ticket. GitHub Premium Support can help you with:

⭕ **A.** writing scripts.
✅ **B.** installing GitHub Enterprise Server.
⭕ **C.** setting up hardware.
⭕ **D.** integrating with third-party applications.

**Correct answer:** B
**Most voted:** B

<a id="q1-2"></a>
## Q1.2 (ID 959290)

You need to contact GitHub Premium Support. What are valid reasons for submitting a support ticket? (Each answer presents a complete solution. Choose two.)

⭕ **A.** license renewal
⭕ **B.** hardware setup issues or errors
✅ **C.** business impact from security issues within your organization
✅ **D.** outages on GitHub.com affecting core Git functionality

**Correct answer:** C, D
**Most voted:** CD

<a id="q1-3"></a>
## Q1.3 (ID 959291)

Which of the following is a key benefit of using GitHub Marketplace Apps in an enterprise?

⭕ **A.** They guarantee no downtime during enterprise GitHub maintenance windows
✅ **B.** They often include integrations with external services, reducing the need for custom code
⭕ **C.** Apps eliminate the need for GitHub Actions entirely
⭕ **D.** All apps come pre-approved by GitHub's internal security team

**Correct answer:** B
**Most voted:** B

<a id="q1-4"></a>
## Q1.4 (ID 959292)

You need to create a support bundle for your GitHub Enterprise Server instance with the hostname ghe.avocado.corp. What command should you use to create a support bundle?

✅ **A.** ssh -p 122[email protected]-- 'ghe-support-bundle -o' > support-bundle.tgz
⭕ **B.** ssh -p 122[email protected]– 'ghe-diagnostics' > support-bundle.tgz
⭕ **C.** curl -u admin https://ghe.avocado.corp/diagnostics/support-bundle.tgz -o
⭕ **D.** ssh -p 122[email protected]-- 'ghe-config generate-support-bundle' > support-bundle.tgz

**Correct answer:** A
**Most voted:** A

<a id="q1-5"></a>
## Q1.5 (ID 959293)

What do you need to successfully generate a support bundle on a GitHub Enterprise Server?

⭕ **A.** Approval from GitHub Support
⭕ **B.** A custom GitHub Action in the root repo
✅ **C.** Administrator SSH access to the appliance
⭕ **D.** A GitHub App with read:org permissions

**Correct answer:** C
**Most voted:** C

<a id="q1-6"></a>
## Q1.6 (ID 1028446)

What should you do to subscribe GitHub Apps to events in a repository?

⭕ **A.** Poll the REST API.
⭕ **B.** Use GitHub Actions workflow events.
⭕ **C.** Read from the repository’s commit history.
✅ **D.** Define event subscriptions in the app’s webhook settings.

**Correct answer:** D
**Most voted:** D

<a id="q1-7"></a>
## Q1.7 (ID 1028447)

Which of the following accurately compares GitHub Apps and OAuth Apps with respect to automation?

⭕ **A.** OAuth Apps rotate tokens automatically, GitHub Apps require manual updates
⭕ **B.** OAuth Apps are mandatory for GitHub Actions
⭕ **C.** GitHub Apps can impersonate users directly
✅ **D.** GitHub Apps offer better granularity and security for automation

**Correct answer:** D
**Most voted:** D

<a id="q1-8"></a>
## Q1.8 (ID 1028448)

Which tool or workflow would you recommend to ensure consistent development environment setup across development teams in a GitHub Enterprise setup?

⭕ **A.** Configuring secrets manually for each developer
⭕ **B.** Using shell scripts stored in each user's local machine
✅ **C.** Using GitHub Codespaces with devcontainer.json
⭕ **D.** Relying on README instructions for environment setup

**Correct answer:** C
**Most voted:** C

<a id="q1-9"></a>
## Q1.9 (ID 1028449)

Where do you find your current rate limit quota?

⭕ **A.** in the GitHub Insights current rate limit metrics
⭕ **B.** in the rate limit section of the organization dashboard
✅ **C.** in the response header of the API calls you make
⭕ **D.** in the current rate limits section of the audit log

**Correct answer:** C
**Most voted:** C

<a id="q1-10"></a>
## Q1.10 (ID 1028450)

You have a GitHub Enterprise Server instance named Server1 that has GitHub Actions enabled. All workflows run on self-hosted runners.
Your company uses a proxy for GitHub Actions.
Users report that many workflow runs fail when the workflow attempts to upload artifacts.
You need to collect diagnostics from Server1 and generate a GitHub Support request for the issue.
What should you do?

✅ **A.** From the Management Console, create and download a support bundle.
⭕ **B.** Download the GitHub Actions runner logs from the affected repositories.
⭕ **C.** Submit a GitHub Support ticket and ask GitHub Support to directly access Server1 to collect logs.
⭕ **D.** On Server1, run the ghe-actions-check diagnostic command.

**Correct answer:** A
**Most voted:** A

<a id="q2-3"></a>
## Q2.3 (ID 315271)

When comparing a partner identity provider integration with a non-partner identity management solution for GitHub Enterprise Managed Users, which statement is Correct?

⭕ **A.** The non-partner identity provider integrations can utilize OIDC for authentication.
⭕ **B.** The non-partner identity provider integrations require manual configuration of SAML 2.0 details.
⭕ **C.** The partner identity provider integrations support fewer GitHub-supported authentication methods.
✅ **D.** The partner identity provider integrations rely on the partner to support the application on the partner IdP.

**Correct answer:** D
**Most voted:** D

### Top explanations
- **PauloJRamos** (1 upvotes [Most Recent, Selected Answer: D]): GitHub's documentation states that when using a supported partner IdP (such as Entra ID, Okta, or PingFederate), GitHub provides support for the integration, and the partner supports the application on the partner IdP

<a id="q3-4"></a>
## Q3.4 (ID 315274)

How does metered billing work in GitHub Enterprise Cloud with Enterprise Managed Users (EMU)?

⭕ **A.** Billing is based on number of total users in the enterprise
✅ **B.** Billing is based on owners and members of GitHub organizations
⭕ **C.** Billing is based on total users in the enterprise that are not dormant
⭕ **D.** Billing is based on the number of users created in Azure AD

**Correct answer:** B
**Most voted:** B

### Top explanations
- **LazLol74** (2 upvotes [Selected Answer: B]): Correct answer is B. If you thick about enterprise Teams you will have the answer.
  I can have 10 member in my enterprise teams to allow copilot access without be charged for ghe cost.
- **Snap0r** (1 upvotes [Most Recent]): Billing is based on owners and members of GitHub organizations. Users who exist in the enterprise but are not affiliated with an organization do not consume a license. Dormant organization members may still consume a license right?
- **barxan1** (1 upvotes [Selected Answer: C]): Correct, except inactive users
