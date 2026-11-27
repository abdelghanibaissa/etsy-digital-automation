use std::fs;
use std::path::PathBuf;
use std::sync::RwLock;

use chrono::Utc;

use crate::models::{AtelierDatabase, ListingDraft, NicheIdea, RunStatus, StudioRun};

pub struct AtelierStore {
    db_path: PathBuf,
    state: RwLock<AtelierDatabase>,
}

impl AtelierStore {
    pub fn open(data_dir: PathBuf) -> Result<Self, String> {
        fs::create_dir_all(&data_dir).map_err(|e| format!("Failed creating data dir: {e}"))?;
        let db_path = data_dir.join("atelier_db.json");
        let db = if db_path.exists() {
            let raw = fs::read_to_string(&db_path)
                .map_err(|e| format!("Failed reading atelier_db.json: {e}"))?;
            serde_json::from_str(&raw).unwrap_or_default()
        } else {
            AtelierDatabase::default()
        };

        Ok(Self {
            db_path,
            state: RwLock::new(db),
        })
    }

    fn persist_locked(&self, db: &AtelierDatabase) -> Result<(), String> {
        let tmp = self.db_path.with_extension("json.tmp");
        let serialized =
            serde_json::to_string_pretty(db).map_err(|e| format!("Serialize error: {e}"))?;
        fs::write(&tmp, serialized).map_err(|e| format!("Write temp db error: {e}"))?;
        fs::rename(&tmp, &self.db_path).map_err(|e| format!("Atomic rename db error: {e}"))?;
        Ok(())
    }

    pub fn list_niches(&self) -> Vec<NicheIdea> {
        let mut items = self.state.read().expect("rwlock").niches.clone();
        items.sort_by(|a, b| {
            b.opportunity_score
                .partial_cmp(&a.opportunity_score)
                .unwrap_or(std::cmp::Ordering::Equal)
        });
        items
    }

    pub fn upsert_niches(&self, incoming: Vec<NicheIdea>) -> Result<Vec<NicheIdea>, String> {
        let mut guard = self.state.write().expect("rwlock");
        for idea in incoming {
            if let Some(existing) = guard
                .niches
                .iter_mut()
                .find(|n| n.keyword.eq_ignore_ascii_case(&idea.keyword))
            {
                *existing = idea;
            } else {
                guard.niches.push(idea);
            }
        }
        guard.niches.sort_by(|a, b| {
            b.opportunity_score
                .partial_cmp(&a.opportunity_score)
                .unwrap_or(std::cmp::Ordering::Equal)
        });
        self.persist_locked(&guard)?;
        Ok(guard.niches.clone())
    }

    pub fn get_niche(&self, id: &str) -> Option<NicheIdea> {
        self.state
            .read()
            .expect("rwlock")
            .niches
            .iter()
            .find(|n| n.id == id)
            .cloned()
    }

    pub fn delete_niche(&self, id: &str) -> Result<(bool, Vec<NicheIdea>), String> {
        let mut guard = self.state.write().expect("rwlock");
        let before = guard.niches.len();
        guard.niches.retain(|n| n.id != id);
        let removed = guard.niches.len() < before;
        if removed {
            self.persist_locked(&guard)?;
        }
        let mut items = guard.niches.clone();
        items.sort_by(|a, b| {
            b.opportunity_score
                .partial_cmp(&a.opportunity_score)
                .unwrap_or(std::cmp::Ordering::Equal)
        });
        Ok((removed, items))
    }

    pub fn clear_niches(&self) -> Result<(), String> {
        let mut guard = self.state.write().expect("rwlock");
        guard.niches.clear();
        self.persist_locked(&guard)
    }

    pub fn delete_run(&self, run_id: &str) -> Result<(Option<StudioRun>, Vec<StudioRun>), String> {
        let mut guard = self.state.write().expect("rwlock");
        let pos = guard.runs.iter().position(|r| r.run_id == run_id);
        let removed = pos.map(|i| guard.runs.remove(i));
        if removed.is_some() {
            self.persist_locked(&guard)?;
        }
        let mut items = guard.runs.clone();
        items.sort_by(|a, b| b.created_at.cmp(&a.created_at));
        Ok((removed, items))
    }

    pub fn delete_run_asset(
        &self,
        run_id: &str,
        relative_path: &str,
    ) -> Result<Option<StudioRun>, String> {
        let mut guard = self.state.write().expect("rwlock");
        let updated = if let Some(run) = guard.runs.iter_mut().find(|r| r.run_id == run_id) {
            run.assets.retain(|a| a.relative_path != relative_path);
            run.updated_at = Utc::now();
            Some(run.clone())
        } else {
            None
        };
        if updated.is_some() {
            self.persist_locked(&guard)?;
        }
        Ok(updated)
    }

    pub fn list_runs(&self) -> Vec<StudioRun> {
        let mut items = self.state.read().expect("rwlock").runs.clone();
        items.sort_by(|a, b| b.created_at.cmp(&a.created_at));
        items
    }

    pub fn get_run(&self, run_id: &str) -> Option<StudioRun> {
        self.state
            .read()
            .expect("rwlock")
            .runs
            .iter()
            .find(|r| r.run_id == run_id)
            .cloned()
    }

    pub fn save_run(&self, run: StudioRun) -> Result<StudioRun, String> {
        let mut guard = self.state.write().expect("rwlock");
        if let Some(existing) = guard.runs.iter_mut().find(|r| r.run_id == run.run_id) {
            *existing = run.clone();
        } else {
            guard.runs.push(run.clone());
        }
        self.persist_locked(&guard)?;
        Ok(run)
    }

    pub fn update_run_listing(
        &self,
        run_id: &str,
        listing: ListingDraft,
        status: Option<RunStatus>,
    ) -> Result<Option<StudioRun>, String> {
        let mut guard = self.state.write().expect("rwlock");
        let updated = if let Some(run) = guard.runs.iter_mut().find(|r| r.run_id == run_id) {
            run.listing = listing;
            if let Some(st) = status {
                run.status = st;
            }
            run.updated_at = Utc::now();
            Some(run.clone())
        } else {
            None
        };
        if updated.is_some() {
            self.persist_locked(&guard)?;
        }
        Ok(updated)
    }

    pub fn update_run_status(
        &self,
        run_id: &str,
        status: RunStatus,
    ) -> Result<Option<StudioRun>, String> {
        let mut guard = self.state.write().expect("rwlock");
        let updated = if let Some(run) = guard.runs.iter_mut().find(|r| r.run_id == run_id) {
            run.status = status;
            run.updated_at = Utc::now();
            Some(run.clone())
        } else {
            None
        };
        if updated.is_some() {
            self.persist_locked(&guard)?;
        }
        Ok(updated)
    }
}
