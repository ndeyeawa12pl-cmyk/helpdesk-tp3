#!/bin/bash
systemctl daemon-reload
systemctl enable helpdesk
systemctl restart helpdesk
systemctl restart nginx
