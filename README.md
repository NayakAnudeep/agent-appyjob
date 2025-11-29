# Job Application Agent

An intelligent, fully automated job application agent that applies to jobs on Jobright using a combination of DOM manipulation and vision-based AI.

## Features

- **Dual-Agent System**:
  - **DOM Agent**: Fast, efficient form filling using DOM manipulation
  - **Vision Agent**: AI-powered backup using Claude's vision capabilities for complex forms

- **Fully Automated**: Automatically searches, filters, and applies to jobs based on your profile

- **Smart Form Filling**: Intelligently identifies form fields and fills them with appropriate information

- **Jobright Integration**: Optimized for Jobright.ai platform

- **Configurable**: Customize application limits, delays, and preferences

- **Logging & Screenshots**: Comprehensive logging and screenshot capture for monitoring

## Architecture

```
job_agent/
├── src/
│   ├── agents/          # DOM and Vision agents
│   ├── config/          # Settings and user profile
│   ├── platforms/       # Platform-specific integrations (Jobright)
│   ├── utils/           # Browser automation and logging
│   └── orchestrator.py  # Main coordination logic
├── data/                # User profile and resume storage
├── logs/                # Application logs and screenshots
└── main.py             # Entry point
```

## Setup

### 1. Prerequisites

- Python 3.8 or higher
- An Anthropic API key (for Claude vision capabilities)
- A Jobright account

### 2. Installation

```bash
# Clone or navigate to the project directory
cd job_agent

# Create a virtual environment
python3 -m venv venv

# Activate the virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

### 3. Configuration

#### 3.1 Environment Variables

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env`:

```env
# Anthropic API Key (get from https://console.anthropic.com/)
ANTHROPIC_API_KEY=your_api_key_here

# Jobright credentials
JOBRIGHT_EMAIL=your_email@example.com
JOBRIGHT_PASSWORD=your_password

# Application settings
HEADLESS=false                      # Set to true for headless mode
MAX_APPLICATIONS_PER_SESSION=10     # Max jobs to apply to per run
APPLICATION_DELAY_SECONDS=30        # Delay between applications
```

#### 3.2 User Profile

Copy the template and customize with your information:

```bash
cp data/user_profile_template.json data/user_profile.json
```

Edit `data/user_profile.json` with your:
- Personal information (name, email, phone, location)
- Work experience
- Education
- Skills
- Job preferences
- Resume path

#### 3.3 Resume

Place your resume PDF in the `data/` directory and update the `resume_path` in your user profile:

```bash
cp /path/to/your/resume.pdf data/resume.pdf
```

## Usage

### Basic Usage

```bash
python main.py
```

This will:
1. Login to Jobright
2. Search for jobs matching your preferences
3. Apply to jobs automatically using DOM and vision agents
4. Save logs and screenshots to `logs/`

### Configuration Options

Edit `.env` to customize behavior:

- `HEADLESS=true`: Run browser in headless mode (no GUI)
- `MAX_APPLICATIONS_PER_SESSION=20`: Apply to up to 20 jobs per run
- `APPLICATION_DELAY_SECONDS=60`: Wait 60 seconds between applications

## How It Works

### Application Flow

1. **Login**: Authenticates with Jobright
2. **Search**: Searches for jobs based on desired titles and locations
3. **Filter**: Retrieves job listings matching criteria
4. **Apply Loop**: For each job:
   - Opens the job and clicks "Apply"
   - **DOM Agent** attempts to fill the form
   - **Vision Agent** fills any remaining fields
   - Verifies form completion using vision
   - Submits the application
   - Waits before next application

### Agent Strategy

```
┌─────────────────┐
│  Job Listing    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  DOM Agent      │ ◄── Try DOM manipulation first
│  (Fast)         │
└────────┬────────┘
         │
         ├─────────► Fields Filled ───┐
         │                            │
         ├─────────► Some Fields      │
         │           Unfilled         │
         │                            │
         ▼                            │
┌─────────────────┐                  │
│  Vision Agent   │ ◄── Backup       │
│  (Intelligent)  │                  │
└────────┬────────┘                  │
         │                            │
         └─────────► Fill Remaining ──┤
                                      │
                                      ▼
                            ┌─────────────────┐
                            │ Vision Verify   │
                            └────────┬────────┘
                                     │
                                     ▼
                            ┌─────────────────┐
                            │    Submit       │
                            └─────────────────┘
```

## Logs and Monitoring

- **Console Output**: Real-time progress and status
- **Log Files**: Detailed logs in `logs/job_agent_YYYYMMDD.log`
- **Screenshots**: Captured at key moments in `logs/`

## Customization

### Adding New Platforms

To add support for other job platforms:

1. Create a new platform class in `src/platforms/`
2. Implement login, search, and navigation methods
3. Update orchestrator to use the new platform

### Extending Field Recognition

To improve field recognition:

1. Edit `src/agents/dom_agent.py`
2. Add patterns to `field_patterns` dict in `identify_field_type()`

### Adjusting Vision Prompts

To customize how the vision agent analyzes forms:

1. Edit `src/agents/vision_agent.py`
2. Modify prompts in `analyze_form()` and `get_filling_instructions()`

## Safety Features

- **Rate Limiting**: Configurable delays between applications
- **Screenshot Logging**: Visual record of all actions
- **Error Handling**: Graceful handling of failures
- **Human-like Behavior**: Randomized delays and natural interactions

## Troubleshooting

### Common Issues

**"User profile not found"**
- Ensure `data/user_profile.json` exists
- Copy from `data/user_profile_template.json`

**"Resume not found"**
- Check the `resume_path` in your user profile
- Ensure the PDF exists at that location

**"Login failed"**
- Verify credentials in `.env`
- Check if Jobright UI has changed

**"No job listings found"**
- Verify your desired job titles are appropriate
- Try broader search terms
- Check Jobright manually to ensure jobs exist

**Vision agent errors**
- Verify your Anthropic API key is valid
- Check API quota/billing status

## Best Practices

1. **Start Small**: Begin with `MAX_APPLICATIONS_PER_SESSION=3` to test
2. **Monitor First Run**: Use `HEADLESS=false` to watch the first run
3. **Review Logs**: Check logs after each session for issues
4. **Update Profile**: Keep your user profile current
5. **Respect Rate Limits**: Don't set delays too low

## Privacy & Security

- All credentials are stored locally in `.env` (never committed to git)
- No data is sent anywhere except to Jobright and Anthropic API
- Logs and screenshots are stored locally
- User profile data remains on your machine

## Contributing

To extend or modify the agent:

1. Fork the project
2. Make your changes
3. Test thoroughly with `HEADLESS=false`
4. Document your changes

## License

This project is for personal use. Ensure you comply with Jobright's Terms of Service when using automation.

## Disclaimer

This tool is for educational and personal use. Automated job applications should be used responsibly:

- Review applications before submission when possible
- Ensure accuracy of information
- Comply with platform Terms of Service
- Use reasonable rate limits
- Monitor for errors

The authors are not responsible for misuse or any consequences of using this tool.

## Support

For issues or questions:
1. Check logs in `logs/` directory
2. Review screenshots for visual debugging
3. Verify configuration in `.env` and `data/user_profile.json`
4. Check that dependencies are installed correctly

### Web UI Dashboard

Start the beautiful web dashboard and control the agent from your browser at `http://127.0.0.1:5000`:

```bash
python -m src.ui.web_app
```

The modern web UI features:
- Start/stop controls with real-time status
- Live statistics dashboard (viewed/started/completed/skipped/failed)
- Animated activity feed with color-coded messages
- Responsive design with glassmorphism effects
- Dark theme optimized for extended viewing

The UI automatically uses your existing `.env` and `data/user_profile.json` configuration.

## Roadmap

Potential future enhancements:
- [ ] Multi-platform support (LinkedIn, Indeed, etc.)
- [ ] Resume tailoring per job
- [ ] Cover letter generation
- [ ] Application tracking dashboard
- [ ] Success rate analytics
- [ ] Job matching score
