# Quick Start Guide

Get your job application agent running in 5 minutes!

## Prerequisites

- Python 3.8+ installed
- Anthropic API key ([Get one here](https://console.anthropic.com/))
- Jobright.ai account

## Quick Setup (5 Steps)

### Step 1: Run Setup Script

```bash
chmod +x setup.sh
./setup.sh
```

Or manually:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

### Step 2: Configure Environment

Edit `.env` with your credentials:

```bash
nano .env  # or use your preferred editor
```

Add:
```env
ANTHROPIC_API_KEY=sk-ant-...
JOBRIGHT_EMAIL=your.email@example.com
JOBRIGHT_PASSWORD=your_password
HEADLESS=false
MAX_APPLICATIONS_PER_SESSION=5
APPLICATION_DELAY_SECONDS=30
```

### Step 3: Setup Your Profile

```bash
cp data/user_profile_template.json data/user_profile.json
nano data/user_profile.json
```

Fill in:
- Your name, email, phone
- Work experience (at least current job)
- Education
- Skills
- Desired job titles
- Desired locations

### Step 4: Add Your Resume

```bash
cp ~/path/to/your/resume.pdf data/resume.pdf
```

Update the `resume_path` in `data/user_profile.json`:
```json
"resume_path": "data/resume.pdf"
```

### Step 5: Run!

```bash
source venv/bin/activate  # If not already activated
python main.py
```

## First Run Checklist

- [ ] `.env` file has valid credentials
- [ ] `data/user_profile.json` exists with your info
- [ ] Resume PDF exists at path specified in profile
- [ ] `HEADLESS=false` for first run (to watch it work)
- [ ] `MAX_APPLICATIONS_PER_SESSION` set to small number (3-5)

## What to Expect

1. **Browser Opens**: You'll see Chrome/Chromium launch
2. **Login**: Agent logs into Jobright
3. **Search**: Searches for jobs matching your criteria
4. **Applications**: For each job:
   - Opens job listing
   - Clicks "Apply"
   - Fills out form using DOM agent
   - Uses vision agent for complex fields
   - Submits application
   - Waits 30 seconds before next one

## Monitoring

- **Console**: Watch real-time progress
- **Browser**: See it working (if `HEADLESS=false`)
- **Logs**: Check `logs/job_agent_YYYYMMDD.log`
- **Screenshots**: Review in `logs/` folder

## After First Run

1. Check `logs/` for screenshots of applications
2. Review log file for any errors
3. Verify applications on Jobright
4. Adjust settings as needed

## Common First-Run Issues

**Import errors**
```bash
# Make sure you're in venv
source venv/bin/activate
# Reinstall dependencies
pip install -r requirements.txt
```

**Login fails**
- Check credentials in `.env`
- Try logging in manually to verify
- Jobright may have changed their UI

**No jobs found**
- Check your `desired_job_titles` in profile
- Try broader terms like "Software Engineer"
- Manually verify jobs exist on Jobright

**API errors**
- Verify Anthropic API key is valid
- Check billing/quota at console.anthropic.com

## Tips for Best Results

1. **Start slow**: Use 3-5 applications for first run
2. **Watch it work**: Keep `HEADLESS=false` initially
3. **Review profiles**: Make sure your user profile is complete
4. **Update regularly**: Keep profile current as you gain experience
5. **Check logs**: Review after each session

## Need Help?

1. Check the full [README.md](README.md)
2. Review logs in `logs/` directory
3. Look at screenshots for visual debugging
4. Verify all configuration files

## Next Steps

Once everything works:

1. Set `HEADLESS=true` for background operation
2. Increase `MAX_APPLICATIONS_PER_SESSION` to desired number
3. Run periodically to apply to new jobs
4. Monitor success rate via logs
5. Adjust delays and settings as needed

---

Happy job hunting! 🎯
