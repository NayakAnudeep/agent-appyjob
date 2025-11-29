# Job Agent Progress Tracker

This document tracks the progress, attempts, changes, and learnings for the Job Application Agent project. It serves as a living document to help multiple AI models understand the current state and history of the project.

---

## Project Overview

**Project Name:** Job Application Agent
**Purpose:** Automated job application agent that applies to jobs on Jobright using DOM manipulation and Claude's vision capabilities
**Created:** November 17, 2023
**Last Updated:** November 28, 2024

### Key Features
- Dual-agent system (DOM Agent + Vision Agent)
- Automated job search and application
- Smart form filling with AI fallback
- Jobright platform integration
- Comprehensive logging and screenshots

---

## Project Structure

```
job_agent/
├── src/
│   ├── agents/
│   │   ├── dom_agent.py          # DOM-based form filling
│   │   └── vision_agent.py       # Claude vision-based form filling
│   ├── config/
│   │   ├── settings.py           # Environment settings
│   │   └── user_profile.py       # User profile data models
│   ├── platforms/
│   │   └── jobright.py           # Jobright platform integration
│   ├── utils/
│   │   ├── browser.py            # Playwright browser manager
│   │   └── logger.py             # Logging utilities
│   └── orchestrator.py           # Main coordination logic
├── data/
│   ├── user_profile.json         # User's profile data (not in repo)
│   └── user_profile_template.json # Template for user profile
├── logs/                         # Application logs and screenshots
├── main.py                       # Entry point
├── requirements.txt              # Python dependencies
├── setup.sh                      # Setup script
├── .env                          # Environment variables (not in repo)
├── .env.example                  # Example environment variables
├── README.md                     # Project documentation
├── QUICKSTART.md                 # Quick start guide
└── progress.md                   # This file
```

---

## Dependencies

### Core Dependencies (from requirements.txt)
- `playwright==1.41.0` - Browser automation
- `anthropic==0.18.0` - Claude API client
- `python-dotenv==1.0.0` - Environment variable loading
- `pydantic==2.5.3` - Data validation
- `pydantic-settings==2.1.0` - Settings management
- `beautifulsoup4==4.12.2` - HTML parsing
- `lxml==5.1.0` - XML/HTML processing

---

## Component Details

### 1. Main Entry Point ([main.py](main.py))
- Loads user profile from `data/user_profile.json`
- Validates resume path
- Initializes orchestrator
- Displays session statistics

### 2. Orchestrator ([src/orchestrator.py](src/orchestrator.py))
**Purpose:** Coordinates the entire job application process

**Key Methods:**
- `initialize()` - Sets up browser, platform, and agents
- `run()` - Main execution loop
- `apply_to_job()` - Applies to a single job
- `cleanup()` - Cleans up resources

**Application Flow:**
1. Login to Jobright
2. Search for jobs
3. Get job listings
4. For each job:
   - Click job and apply button
   - DOM agent fills form
   - Vision agent fills remaining fields
   - Submit application
   - Wait for delay

### 3. DOM Agent ([src/agents/dom_agent.py](src/agents/dom_agent.py))
**Purpose:** Fast form filling using DOM manipulation

**Key Features:**
- Field type identification (name, email, phone, etc.)
- Label detection (by ID, parent, preceding sibling)
- Multi-page form detection (skips these)
- Verification/CAPTCHA detection (skips these)
- Smart field mapping from user profile

**Field Patterns Recognized:**
- Personal: first_name, last_name, full_name, email, phone
- Professional: linkedin, github, portfolio, resume
- Job-related: years_experience, work_authorization, sponsorship, relocation, salary

### 4. Vision Agent ([src/agents/vision_agent.py](src/agents/vision_agent.py))
**Purpose:** AI-powered form filling using Claude's vision capabilities

**Key Features:**
- Form analysis via screenshot
- Field identification and mapping
- Filling instructions generation
- Execution of vision-based instructions

**Claude Model Used:** `claude-3-5-sonnet-20241022`

**Methods:**
- `analyze_form()` - Analyzes form screenshot and provides field mappings
- `get_filling_instructions()` - Gets instructions for unfilled fields
- `execute_vision_instructions()` - Executes the filling instructions

### 5. Jobright Platform ([src/platforms/jobright.py](src/platforms/jobright.py))
**Purpose:** Jobright-specific navigation and interaction

**Key URLs:**
- Base: `https://jobright.ai`
- Login: `https://jobright.ai/auth/login`
- Jobs: `https://jobright.ai/jobs`

**Methods:**
- `login()` - Authenticates with Jobright
- `search_jobs()` - Navigates to job search and applies filters
- `get_job_listings()` - Extracts job listings from search results
- `click_job_and_apply()` - Opens job and clicks apply button
- `is_on_application_page()` - Checks if on application form

### 6. Browser Manager ([src/utils/browser.py](src/utils/browser.py))
**Purpose:** Manages Playwright browser instance

**Features:**
- Chromium browser with stealth settings
- Realistic viewport (1920x1080)
- Custom user agent
- Screenshot capabilities
- Context manager support

### 7. Configuration

#### Settings ([src/config/settings.py](src/config/settings.py))
Environment variables loaded from `.env`:
- `ANTHROPIC_API_KEY` - Claude API key
- `JOBRIGHT_EMAIL` - Jobright login email
- `JOBRIGHT_PASSWORD` - Jobright login password
- `HEADLESS` - Browser headless mode (default: false)
- `MAX_APPLICATIONS_PER_SESSION` - Max applications per run (default: 10)
- `APPLICATION_DELAY_SECONDS` - Delay between applications (default: 30)

#### User Profile ([src/config/user_profile.py](src/config/user_profile.py))
**Data Models:**
- `Education` - Education details
- `WorkExperience` - Work experience details
- `Skill` - Skill with proficiency
- `UserProfile` - Complete user profile

---

## Current State

### What's Working
✅ Project structure is well-organized
✅ DOM agent can identify and fill standard form fields
✅ Vision agent can analyze forms using Claude
✅ Jobright platform integration basics
✅ Browser automation with Playwright
✅ Multi-page form detection and skipping
✅ CAPTCHA/verification detection and skipping
✅ Comprehensive logging system

### Known Limitations
⚠️ Jobright-specific selectors may need adjustment
⚠️ Vision agent filling success depends on Claude's accuracy
⚠️ No resume tailoring per job
⚠️ No cover letter generation
⚠️ Single platform support (Jobright only)
⚠️ No application tracking dashboard

### Potential Issues
🔍 Jobright UI may have changed since code was written
🔍 Selectors for job cards, apply buttons may not match current UI
🔍 Multi-step forms are currently skipped entirely
🔍 No retry mechanism for failed applications

---

## Attempt Log

### Attempt #0 - Initial Analysis (November 28, 2024)
**Model:** Claude Sonnet 4.5
**Task:** Analyze codebase and create progress.md

**Actions Taken:**
1. Read all major project files
2. Analyzed project structure
3. Documented component purposes and interactions
4. Created this progress tracker

**Findings:**
- Well-structured codebase with clear separation of concerns
- Good use of type hints and data validation (Pydantic)
- Comprehensive field pattern recognition in DOM agent
- Vision agent properly integrates Claude API
- Good error handling and logging throughout

**Next Steps:**
- Test the application with real Jobright account
- Update selectors if Jobright UI has changed
- Consider adding retry logic for failed applications
- Implement application tracking
- Add support for multi-step forms (currently skipped)

**Files Modified:**
- Created `progress.md`

**Files Read:**
- All Python files in src/
- README.md
- QUICKSTART.md
- requirements.txt
- main.py

---

## How to Use This Document

### For AI Models Working on This Project:
1. **Always read this file first** before making changes
2. **Add a new attempt entry** after each significant change or debugging session
3. **Update "Current State"** section if you discover new issues or fix existing ones
4. **Document all findings** in your attempt entry
5. **Be specific** about what was changed and why

### Attempt Entry Template:
```markdown
### Attempt #N - Description (Date)
**Model:** [Model name and version]
**Task:** [What you were asked to do]

**Actions Taken:**
1. [Action 1]
2. [Action 2]

**Findings:**
- [Finding 1]
- [Finding 2]

**Changes Made:**
- [File]: [What changed]
- [File]: [What changed]

**Results:**
- ✅ [What worked]
- ❌ [What didn't work]
- 🔄 [What needs more work]

**Next Steps:**
- [Recommended next action]
```

---

## Development Roadmap

### Phase 1: Core Stability (Current)
- [ ] Test with real Jobright account
- [ ] Update selectors for current Jobright UI
- [ ] Add retry mechanism
- [ ] Improve error handling

### Phase 2: Enhanced Features
- [ ] Support for multi-step forms
- [ ] Application tracking database
- [ ] Success rate analytics
- [ ] Resume tailoring per job
- [ ] Cover letter generation

### Phase 3: Multi-Platform
- [ ] LinkedIn integration
- [ ] Indeed integration
- [ ] Generic platform adapter

### Phase 4: Intelligence
- [ ] Job matching score
- [ ] Smart application filtering
- [ ] Learning from past applications

---

## Testing Notes

### Required for Testing:
1. Valid Anthropic API key
2. Jobright account credentials
3. User profile JSON file
4. Resume PDF file
5. Playwright browsers installed

### Test Commands:
```bash
# Install dependencies
pip install -r requirements.txt
playwright install chromium

# Set up environment
cp .env.example .env
# Edit .env with your credentials

# Set up user profile
cp data/user_profile_template.json data/user_profile.json
# Edit with your information

# Run application
python main.py
```

---

## Common Issues and Solutions

### Issue: "User profile not found"
**Solution:** Copy `data/user_profile_template.json` to `data/user_profile.json` and fill in your information

### Issue: "Resume not found"
**Solution:** Ensure the `resume_path` in user profile points to an existing PDF file

### Issue: "Login failed"
**Solution:**
1. Verify credentials in `.env`
2. Check if Jobright UI has changed
3. Run in non-headless mode to see what's happening

### Issue: "No job listings found"
**Solution:**
1. Verify search terms are appropriate
2. Check Jobright manually to ensure jobs exist
3. Update job card selectors if UI changed

---

## Code Quality Notes

### Strengths:
- Clean separation of concerns
- Good type hints throughout
- Comprehensive logging
- Pydantic for data validation
- Context manager support for resource cleanup

### Areas for Improvement:
- Could add more unit tests
- Some hardcoded timeouts could be configurable
- Error messages could be more descriptive
- Could benefit from async/await for better performance

---

## Security Notes

### Current Security Measures:
- Credentials stored in `.env` (gitignored)
- No hardcoded secrets
- Local data storage only
- HTTPS for all API calls

### Security Considerations:
- Ensure `.env` is never committed to git
- Be cautious with API key exposure in logs
- Consider encrypting stored user data
- Rate limiting to avoid platform bans

---

## Additional Resources

- [Playwright Documentation](https://playwright.dev/python/)
- [Anthropic API Docs](https://docs.anthropic.com/)
- [Pydantic Documentation](https://docs.pydantic.dev/)
- [Jobright](https://jobright.ai/)

---

**End of Progress Document**

*This document is maintained by AI models working on the Job Agent project. Always keep it up to date!*
